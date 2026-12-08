# SPDX-License-Identifier: GPL-3.0-only
"""Small things that must stay true about the repository itself (audit 6.1 to 6.7)."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

import mathix
from mathix.platform.filesystem import FilesystemError, safe_copy_tree

ROOT = Path(__file__).resolve().parents[2]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_6_1_a_failed_tree_copy_reports_the_real_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "src"
    source.mkdir()

    def boom(*args: object, **kwargs: object) -> None:
        raise PermissionError("no permission to read the folder")

    monkeypatch.setattr("mathix.platform.filesystem.shutil.copytree", boom)
    with pytest.raises(FilesystemError, match="no permission to read the folder"):
        safe_copy_tree(source, tmp_path / "dst")


def test_6_3_autosave_does_not_pretend_qt_is_optional() -> None:
    text = _read("src/mathix/editor/autosave.py")
    assert "QObject = object" not in text
    assert "PYSIDE_AVAILABLE" not in text


def test_6_4_grid_docstring_names_only_files_that_exist() -> None:
    text = _read("src/mathix/math/rendering/grid.py")
    for name in re.findall(r"``(\w+\.py)``", text):
        assert (ROOT / "src/mathix/math/rendering" / name).is_file(), name


def test_6_4_release_notes_do_not_promise_features_that_do_not_exist() -> None:
    text = _read("RELEASE-NOTES.md").lower()
    assert "folder tree, tabs" not in text
    assert "tabs, search" not in text


def test_6_4_the_version_has_one_source() -> None:
    pyproject = tomllib.loads(_read("pyproject.toml"))
    assert "version" not in pyproject["project"]
    assert "version" in pyproject["project"]["dynamic"]
    assert pyproject["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "mathix.__version__"}
    assert re.fullmatch(r"\d+\.\d+\.\d+", mathix.__version__)


def test_6_4_the_changelog_links_to_an_existing_tag_format() -> None:
    changelog = _read("CHANGELOG.md")
    link = f"[{mathix.__version__}]: https://github.com/adamjeiel/mathix/releases/tag/v"
    assert link in changelog


def test_6_5_mypy_blocks_the_build_and_python_313_is_tested() -> None:
    ci = _read(".github/workflows/ci.yml")
    mypy_step = ci.split("mypy src", 1)[1].split("- name:", 1)[0]
    assert "continue-on-error" not in mypy_step
    assert '"3.13"' in ci


def test_6_5_ci_builds_the_wheel_and_runs_it_in_a_clean_environment() -> None:
    ci = _read(".github/workflows/ci.yml")
    assert "python -m build" in ci
    assert "--version" in ci
    assert "--headless" in ci
    assert "venv" in ci


def test_6_6_security_policy_and_dependabot_exist() -> None:
    assert "vulnerab" in _read("SECURITY.md").lower()
    dependabot = _read(".github/dependabot.yml")
    assert 'package-ecosystem: "pip"' in dependabot
    assert 'package-ecosystem: "github-actions"' in dependabot


def test_6_7_test_folders_are_not_empty_placeholders() -> None:
    for folder in ("tests/integration", "tests/ui"):
        assert not (ROOT / folder / ".gitkeep").exists(), folder
        assert any((ROOT / folder).glob("test_*.py")), folder
