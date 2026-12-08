# SPDX-License-Identifier: GPL-3.0-only
"""Things that must agree before a release: version numbers, changelog, shipped files."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import mathix
from mathix.platform.desktop_entry import ICON_SIZES

ROOT = Path(__file__).resolve().parents[2]


def test_pyproject_takes_the_version_from_the_code() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "version" not in pyproject["project"]
    assert pyproject["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "mathix.__version__"}


def test_changelog_has_a_section_for_the_current_version() -> None:
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(
        rf"^## \[{re.escape(mathix.__version__)}\] - \d{{4}}-\d{{2}}-\d{{2}}$", changelog, re.M
    )


def test_every_icon_size_the_launcher_installs_exists() -> None:
    icons = ROOT / "src" / "mathix" / "ui" / "resources" / "icons"
    for size in ICON_SIZES:
        assert (icons / f"mathix-{size}.png").is_file(), size


def test_data_files_are_listed_for_packaging() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = pyproject["tool"]["setuptools"]["package-data"]["mathix"]
    assert "ui/resources/icons/*.png" in patterns
    assert "i18n/locales/*.json" in patterns
