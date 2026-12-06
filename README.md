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
7. **User Privacy & Data Integrity:** Absolute privacy with local storage, plus automatic local backups.

## Technology Stack

- **Language:** Python 3.11+
- **GUI Framework:** PySide6 (Qt Widgets)
- **Testing:** pytest, pytest-qt
- **Linting & Formatting:** Ruff
- **Type Checking:** mypy
- **Formula rendering:** matplotlib mathtext (plus an own layout for matrices, `cases`, `align`)
- **Version Control:** Git
- **Distribution:** Flatpak (future roadmap)

## Current Development Status

Mathix is in **Phase 6 (formula rendering) just implemented** and ready for real-use testing. The foundation, core domain, editor, math subsystem and UI exist; what is left toward the MVP is the language selector and release packaging.

**Working today:**

- Native Qt Widgets Markdown editor with math notebook grid, line numbers and Markdown highlighting
- Shortcuts: Ctrl+N (new note), Ctrl+S (save), Ctrl+B / Ctrl+I (bold / italic), Ctrl+\ (sidebar), Ctrl+Enter (show the formula under the cursor)
- Compact auto-hide sidebar showing the real folders and `.md` notes of the library
- Create, rename and delete notes and folders from the app (delete goes to the system trash)
- Autosave with atomic writes, and a warning if a note is changed outside Mathix while open
- Automatic periodic backups
- Settings window (startup library, fonts, autosave delay, grid, backups, ...)
- Compact right-side math symbol toolbar
- Formulas drawn in a popup under the cursor: write `$...$` or `$$...$$` and rest the text cursor inside it (or press Ctrl+Enter), or rest the mouse over it; matrices, `cases` and `align` are supported
- Gruvbox (dark) theme
- Four languages: English, Português (Brasil), Español, Deutsch (Settings > General; applied on the next start)

**Not done yet (see `docs/development/scope.md`):** release packaging (`.desktop` launcher, GitHub release). Step-by-step solving is a later project (`docs/decisions/0003-solving-engine.md`).

The application can be launched with `python3 -m mathix` or `mathix` after installation.

## Requirements

- Python 3.11 or higher
- PySide6
- Linux operating system (initially optimized and tested on Zorin OS)

## Environment Setup Instructions

1. Clone the repository:
   ```bash
   git clone https://github.com/adamjeiel/mathix.git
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

## Development and Testing Commands

- **Run code quality checks with Ruff:**
  ```bash
  ruff check src tests
  ruff format --check src tests
  ```
- **Format code with Ruff:**
  ```bash
  ruff format src tests
  ```
- **Run type checks with mypy:**
  ```bash
  mypy src
  ```
- **Run the whole test suite:**
  ```bash
  pytest
  ```
- **Run only the unit tests, or only the interface tests:**
  ```bash
  pytest tests/unit
  pytest tests/unit/ui
  ```
- **Run interface tests without a screen (servers, CI):** set the Qt offscreen platform first.
  ```bash
  QT_QPA_PLATFORM=offscreen pytest tests/unit/ui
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
│       ├── i18n/            (texts in English, Português, Español, Deutsch)
│       ├── core/
│       ├── editor/
│       ├── math/
│       ├── ui/
│       └── platform/
│
├── tests/
│   └── unit/            (interface tests are in unit/ui)
│
├── scripts/             (helper scripts, when needed)
│
└── packaging/
    └── flatpak/         (planned)
```

## Data Storage Principles

- **Markdown Files:** All notes are plain UTF-8 text files (`.md`).
- **The disk is the source of truth:** folders and `.md` files on disk *are* the library. The app never requires its own database to read them, and files edited or moved outside Mathix are simply picked up.
- **Filesystem Hierarchy:** Free folder and subfolder structure mirroring user libraries.
- **Atomic Writes:** Temporary file replacement strategy ensures notes are never corrupted during sudden power loss or crashes.
- **Backups:** Automatic periodic `.zip` backups stored locally in `~/.mathix/backups/` (outside the library), only when notes changed. Compatible with third-party sync clients (such as Google Drive desktop clients).

## Offline-First Policy

Mathix does not rely on cloud services, remote servers, or online APIs for operation. All files, math rendering symbols, and metadata reside entirely on local storage.

## Scope and Roadmap

The single source of truth for what is part of the MVP, what comes next and what is postponed
is [`docs/development/scope.md`](docs/development/scope.md). It is intentionally not repeated here
so that the lists cannot drift apart. Important choices (disk as source of truth, how formulas are drawn, the future solving
engine) are recorded in `docs/decisions/`.

## References

- See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed system design and component responsibilities.
- See [AI-GUIDE.md](AI-GUIDE.md) for guidelines, coding standards, and workflows for AI coding agents.
- See [CONTRIBUTING.md](CONTRIBUTING.md) for how to propose changes and [CHANGELOG.md](CHANGELOG.md) for the history of changes.

## License

Mathix is free software licensed under the **GNU General Public License v3.0 (GPLv3)**. See the [LICENSE](LICENSE) file for the full license text.
