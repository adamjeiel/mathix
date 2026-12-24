# Contributing to Mathix

Thank you for your interest. Mathix runs on Linux and Windows and is at version 1.0, so please open an issue to discuss an idea
before investing time in a large change.

## Before you start

1. Read [README.md](README.md), [ARCHITECTURE.md](ARCHITECTURE.md) and [AGENTS.md](AGENTS.md).
   The dependency rules between modules in ARCHITECTURE.md are strict.
2. Check [`docs/development/scope.md`](docs/development/scope.md). Features outside the current scope will not be accepted yet.

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
pre-commit install
```

## Before opening a pull request

```
ruff check src tests
ruff format --check src tests
mypy src
pytest
```

All of these also run automatically in GitHub Actions. Tests that open windows are skipped when PySide6 is not installed, so run the whole suite on a machine that has it. `tests/unit/test_architecture.py` fails if an import breaks the dependency rules of `ARCHITECTURE.md`.

## Style in one minute

- Type hints on every function signature.
- Small functions with clear names; docstrings and comments follow the criterion (see AGENTS.md).
- Notes are always written with the atomic write helper, never with a plain `open(..., "w")`.
- Add or update tests together with the code.
- Add a line to `CHANGELOG.md` for user-visible changes.
- Never write text the user reads directly in the code: add it to every language file and use `tr("key")` (see [`docs/development/translations.md`](docs/development/translations.md)).

## License

By contributing you agree that your contribution is licensed under GPL-3.0-only, like the rest of the project.
