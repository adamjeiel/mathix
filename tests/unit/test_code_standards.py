# SPDX-License-Identifier: GPL-3.0-only
"""The written rules of AGENTS.md that a machine can check: SPDX headers and docstrings."""

from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPDX = "# SPDX-License-Identifier: GPL-3.0-only"
LONG_FUNCTION_LINES = 20


def test_every_python_file_has_the_spdx_header() -> None:
    files = [
        p
        for folder in ("src", "tests", "scripts", "packaging")
        for p in (ROOT / folder).rglob("*.py")
    ]
    missing = [
        str(p.relative_to(ROOT))
        for p in files
        if SPDX not in p.read_text(encoding="utf-8").splitlines()[:3]
    ]
    assert not missing


def test_modules_classes_and_long_functions_have_docstrings() -> None:
    missing = []
    for path in (ROOT / "src" / "mathix").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        where = path.relative_to(ROOT)
        if not ast.get_docstring(tree):
            missing.append(f"{where}: module")
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                required = True
            elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                required = (node.end_lineno or 0) - node.lineno + 1 >= LONG_FUNCTION_LINES
            else:
                continue
            if required and not ast.get_docstring(node):
                missing.append(f"{where}:{node.lineno} {node.name}")
    assert not missing


def test_pre_commit_and_pyproject_use_the_same_ruff_version() -> None:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    hooks = (ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    pinned = re.search(r'"ruff==([\d.]+)"', pyproject)
    hook = re.search(r"ruff-pre-commit\s+rev: v([\d.]+)", hooks)
    assert pinned and hook and pinned[1] == hook[1]
