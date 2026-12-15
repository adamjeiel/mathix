# AI Guide for Mathix Development

This document provides mandatory instructions, coding standards, and workflows for all AI coding agents contributing to the **Mathix** project.

## Project Mission

Mathix is a native Linux note-taking and knowledge organization application built for reliability, offline operation, data integrity, and mathematical study.

## Architectural Boundaries

1. **Core Domain (`core/`):** Must not import UI or PySide6 modules. Contains pure business logic.
2. **UI (`ui/`):** Contains presentation logic only. Must delegate business operations to Core services.
3. **Platform (`platform/`):** Encapsulates all OS-specific filesystem interactions, atomic writes, paths, and backups.
4. **Math (`math/`):** Independent module handling LaTeX, symbol insertion and formula rendering (an image from text, no Qt).
5. **Editor (`editor/`):** Manages text editing, markdown handling, and autosave.

These boundaries are checked by `tests/unit/test_architecture.py` (what each package may import, and that `core/`, `math/`, `platform/` and `i18n/` never import Qt). The full table is in `ARCHITECTURE.md`.

## Coding Standards & Python Conventions

- **Python Version:** 3.11+ with full type hints on every function signature, checked by `mypy src` (configured in `pyproject.toml`).
- **Code Style:** PEP 8 compliance, enforced by Ruff (`ruff check` and `ruff format`).
- **Line Length:** 100 characters (enforced by Ruff).
- **Naming Conventions:**
  - Classes: `PascalCase`
  - Functions and variables: `snake_case`
  - Constants: `UPPER_CASE`
  - Modules: `snake_case`

## Mandatory Code Commenting Rule

**Every logical group of code lines must have comments explaining its purpose and execution, written in English.**

This is a strict project requirement for:
- Python source code.
- Configuration files supporting comments.
- Scripts and tests.
- Classes, methods, and complex functions.
- Filesystem operations, timers, signals, and slots.

Comments must explain:
1. **What** the code block is responsible for.
2. **Why** the operation is necessary when non-obvious.
3. **How** the block participates in the execution flow.

Avoid meaningless comments (`# Increment counter`). Write intent-revealing comments (`# Update the document state after a successful write so the editor no longer reports unsaved changes.`).

All code comments and docstrings must be written in English.

### Why this rule exists and how to apply it well

The project owner is not a programmer and must be able to read the code well enough to stay in
control of it. Comments are therefore a learning and review tool, not decoration. To keep them
useful instead of noisy:

- **Write for a non-programmer reader.** Use plain words. Explain the idea ("keep the old file until the
  new one is fully written") before the technique ("rename the temp file over the target").
- **Do not restate the code.** If a comment only repeats what the line says, delete it and improve the
  name of the variable or function instead. Good names come first, comments second.
- **Prefer small functions with clear names.** A short function with a good name often replaces a comment.
- **Every module starts with a docstring of 2-4 sentences** in plain language: what the file is for, what
  it must never do, and which other modules it talks to.
- **Keep comments true.** When code changes, update or remove the comments next to it in the same change.

## Communication Language Rule

**All conversational communication between the agent and the user must be written in Portuguese (Brazilian Portuguese).**

This applies to:
- Chat responses, explanations, and summaries.
- Questions asked to the user for clarification or approval.
- Every section of the required final response format.

This rule does not change the language of code: all code comments and docstrings must remain in English (see the Mandatory Code Commenting Rule above). User-facing documentation may be written in Portuguese when appropriate.

## Filesystem Safety & Data Integrity

- **Markdown as Truth:** Notes are stored as plain UTF-8 `.md` files. Never alter note content format without explicit architectural approval.
- **Atomic Writes:** Always use atomic write utilities (`platform/atomic_write.py`) when saving notes or configuration files to prevent corruption.
- **Backups:** Respect backup configurations and automated schedules.

## Dependency Management & Prohibited Actions

- Do not introduce new dependencies (especially heavy ones or web frameworks) without explicit user approval.
- Do not introduce SQLite or other databases unless authorized by architecture.
- Do not use Qt WebEngine or web-based editors.
- Never write text the user reads directly in the code. Add a key to every file in `src/mathix/i18n/locales/` and use `tr("key")` (see `docs/development/translations.md`). A test fails if a language is missing a key.
- Formula rendering uses matplotlib mathtext behind the interface defined in `docs/decisions/0002-latex-rendering-engine.md` (accepted). Do not add or switch to another rendering engine (MicroTeX, KaTeX, ...) without a new decision record.
- Do not implement, stub or add dependencies for the step-by-step solving engine; it is the owner's own project (`docs/decisions/0003-solving-engine.md`).
- Do not implement features outside `docs/development/scope.md` (plugins, AI, graph view, calendar, daily notes, task aggregation, visual formula editor, interactive graphs, Google Drive API integration).

## AI Agent Workflow

Every agent must follow this sequence before and during execution:
1. Read `README.md`.
2. Read `ARCHITECTURE.md`.
3. Read `AI-GUIDE.md`.
4. Read `docs/development/scope.md` (the single list of what is MVP, next, and later).
5. Inspect existing code before editing.
6. Identify the responsible module and make minimal, surgical changes.
7. Add or update unit/integration tests.
8. Execute tests and check linting and types (`ruff check`, `ruff format --check`, `mypy src`). Qt tests are skipped where PySide6 is missing: say so in the report instead of calling the run complete.
9. Review final diff.
10. Update `CHANGELOG.md` when the change is visible to users.
11. Report results using the required final response format.

If any task could affect user data, architecture, or scope, stop and ask the user.

## Required Final Response Format

Every agent must conclude a task with:
1. Summary.
2. Files created or modified.
3. Important technical decisions.
4. Tests and commands executed.
5. Actual test results.
6. Remaining issues and risks.
7. Recommended next step.

All sections above must be written in Portuguese, in accordance with the Communication Language Rule.

Never claim a test passed unless it was actually executed.
