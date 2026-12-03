# Mathix

Mathix is a native Linux desktop note-taking and knowledge organization application inspired by Obsidian, initially focused on studying and eventually specialized in mathematics.

## Project Goals

- Provide a reliable, stable, fully offline note-taking environment for Linux.
- Prioritize local-first data storage with Markdown as the sole source of truth.
- Deliver a native Qt desktop interface using PySide6 and Qt Widgets (no Electron, no web-based editors).
- Support direct LaTeX input and offline mathematical rendering.
- Maintain a clean, modular, and extensible architecture designed to be easily maintained by AI coding agents and human developers alike.

## Core Principles

1. **Reliability and Stability:** Predictable behavior, robust error handling, and atomic writes to prevent data corruption.
2. **Fully Offline Operation:** No internet connection required for any core feature, note editing, or math rendering.
3. **Local-First Data Storage:** Users have full ownership of their files stored on local disks.
4. **Markdown as Source of Truth:** Notes are stored as ordinary UTF-8 `.md` files on the filesystem.
5. **Native Qt Interface:** Crisp rendering, native performance, and a responsive widget-based UI.
6. **Modular Architecture:** Clear separation of concerns between core logic, editor, math engine, UI, and platform services.
7. **User Privacy & Data Integrity:** Absolute privacy with local storage and automated background backups.

## Technology Stack

- **Language:** Python 3.11+
- **GUI Framework:** PySide6 (Qt Widgets)
- **Testing:** pytest, pytest-qt
- **Linting & Formatting:** Ruff
- **Version Control:** Git
- **Distribution:** Flatpak (future roadmap)

## Current Development Status

Mathix is in **Phase 5 (UI & Integration)**, still in progress. The foundation, core domain, editor and math subsystem exist; the UI is being finished toward the MVP.

**Working today:**

- Native Qt Widgets Markdown editor with math notebook grid background
- Left sidebar folder tree with auto-hide on typing
- Compact right-side math symbol toolbar (docked)
- Topbar with Open Library, Open Note, and Settings
- Gruvbox (dark) theme with Helvetica font
- Open a library folder, browse its folders and `.md` notes, edit with autosave (atomic writes)

**Not done yet (planned for the MVP):** rendering of LaTeX in the editor, automatic periodic backups, light/dark theme switch and Settings, reopening the last library, creating/renaming/deleting notes and folders from the app, keyboard shortcuts, colored tags.

The application can be launched with `python3 -m mathix` or `mathix` after installation.

## Requirements

- Python 3.11 or higher
- PySide6
- Linux operating system (initially optimized and tested on Zorin OS)

## Environment Setup Instructions

1. Clone the repository:
   ```bash
   git clone https://github.com/username/mathix.git
   cd mathix
   ```

2. Create and activate a Python virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install development dependencies:
   ```bash
   pip install --upgrade pip
   pip install -e .[dev]
   ```

## Installation Instructions

To install Mathix in editable mode for development:
```bash
pip install -e .
```

To run the application package bootstrap:
```bash
python3 -m mathix
```

## Development Commands

- **Run code quality checks with Ruff:**
  ```bash
  ruff check src tests
  ruff format --check src tests
  ```
- **Format code with Ruff:**
  ```bash
  ruff format src tests
  ```
- **Run test suite:**
  ```bash
  pytest
  ```

## Testing Commands

Execute unit tests with pytest:
```bash
pytest tests/unit
```

Execute integration tests:
```bash
pytest tests/integration
```

## Repository Structure

```text
mathix/
├── README.md
├── ARCHITECTURE.md
├── AI-GUIDE.md
├── pyproject.toml
├── .gitignore
├── LICENSE
│
├── docs/
│   ├── decisions/
│   └── development/
│
├── src/
│   └── mathix/
│       ├── __init__.py
│       ├── __main__.py
│       ├── app.py
│       ├── core/
│       ├── editor/
│       ├── math/
│       ├── ui/
│       └── platform/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── ui/
│
├── scripts/
│
└── packaging/
    └── flatpak/
```

## Data Storage Principles

- **Markdown Files:** All notes are plain UTF-8 text files (`.md`).
- **The disk is the source of truth:** folders and `.md` files on disk *are* the library. The app never requires its own database to read them, and files edited or moved outside Mathix are simply picked up.
- **Filesystem Hierarchy:** Free folder and subfolder structure mirroring user libraries.
- **Atomic Writes:** Temporary file replacement strategy ensures notes are never corrupted during sudden power loss or crashes.
- **Backups:** Configurable automatic periodic backups stored locally, compatible with third-party sync clients (such as Google Drive desktop clients).

## Offline-First Policy

Mathix does not rely on cloud services, remote servers, or online APIs for operation. All files, math rendering symbols, and metadata reside entirely on local storage.

## MVP Scope

- Multiple local libraries (one active at a time).
- Free folder/subfolder hierarchy with multi-tag color support.
- Native Qt Widgets Markdown editor with autosave and basic shortcuts (Ctrl+S, Ctrl+B, Ctrl+I).
- Create, rename and delete notes/folders (delete goes to the system trash).
- Direct LaTeX input with offline inline and block rendering (engine to be chosen, see `docs/decisions/0002-latex-rendering-engine.md`).
- Compact right-side math symbol toolbar with auto-hide behavior.
- Automatic periodic local backups.
- Light and dark themes.

## Features Explicitly Postponed

The following features are out of scope for the MVP and are not implemented:
- Plugin system.
- AI features and assistants.
- Graph view.
- Calendar and daily notes.
- Task aggregation.
- Advanced global search.
- Visual formula editor.
- Interactive graphs and calculations.
- Direct Google Drive API integration.
- Tabs and command palette (`Ctrl+P`).

## References

- See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed system design and component responsibilities.
- See [AI-GUIDE.md](AI-GUIDE.md) for guidelines, coding standards, and workflows for AI coding agents.

## License

Mathix is free software licensed under the **GNU General Public License v3.0 (GPLv3)**. See the [LICENSE](LICENSE) file for the full license text.
