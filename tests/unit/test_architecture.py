# SPDX-License-Identifier: GPL-3.0-only
"""The dependency rules of ARCHITECTURE.md, checked on the real imports.

Each top-level package of ``mathix`` may import only the packages listed for it. A new import
that breaks a rule fails here, with the file and the import, instead of slowly turning the
layers into a tangle. To allow a new dependency, change the table here and in ARCHITECTURE.md
in the same commit (and write an architecture decision in ``docs/decisions/``).
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "mathix"

# package -> the Mathix packages it may import (itself is always allowed)
ALLOWED = {
    "ui": {"core", "editor", "math", "platform", "i18n"},
    "editor": {"platform", "i18n"},
    "math": {"i18n"},
    "core": {"platform", "i18n"},
    "platform": {"i18n"},
    "i18n": set(),
}
# packages that must work without Qt (so they can be tested and reused without a display)
NO_QT = {"core", "math", "platform", "i18n"}


def _imports(path: Path) -> list[str]:
    """Every module a file imports, as dotted names."""
    names: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.append(node.module)
        elif isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
    return names


def _files(package: str) -> list[Path]:
    return sorted((SRC / package).rglob("*.py"))


@pytest.mark.parametrize("package", sorted(ALLOWED))
def test_a_package_imports_only_what_the_architecture_allows(package: str) -> None:
    allowed = ALLOWED[package] | {package}
    broken = []
    for path in _files(package):
        for module in _imports(path):
            parts = module.split(".")
            if parts[0] == "mathix" and len(parts) > 1 and parts[1] not in allowed:
                broken.append(f"{path.relative_to(SRC)} imports {module}")
    assert broken == []


@pytest.mark.parametrize("package", sorted(NO_QT))
def test_the_packages_without_a_window_do_not_import_qt(package: str) -> None:
    broken = [
        f"{path.relative_to(SRC)} imports {module}"
        for path in _files(package)
        for module in _imports(path)
        if module.split(".")[0] in ("PySide6", "shiboken6")
    ]
    assert broken == []
