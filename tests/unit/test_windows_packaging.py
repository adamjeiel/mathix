# SPDX-License-Identifier: GPL-3.0-only
"""The Windows package must stay consistent with the rest of the repository.

The build itself only runs on Windows (GitHub Actions); these checks catch the mistakes
that would be found only after a release.
"""

from __future__ import annotations

import re
from pathlib import Path

import mathix

ROOT = Path(__file__).resolve().parents[2]
PACKAGING = ROOT / "packaging" / "windows"


def _read(name: str) -> str:
    return (PACKAGING / name).read_text(encoding="utf-8")


def test_every_file_of_the_package_exists() -> None:
    for name in ("build.ps1", "mathix.spec", "mathix.iss", "make_ico.py", "entry.py", "README.md"):
        assert (PACKAGING / name).is_file(), name
    assert (ROOT / ".github" / "workflows" / "windows.yml").is_file()


def test_the_build_script_finds_the_version_where_it_really_is() -> None:
    pattern = re.search(r"-notmatch '([^']+)'", _read("build.ps1"))
    assert pattern is not None
    source = (ROOT / "src" / "mathix" / "__init__.py").read_text(encoding="utf-8")
    found = re.search(pattern.group(1), source)
    assert found is not None
    assert found.group(1) == mathix.__version__


def test_the_installer_takes_its_version_from_the_build_script() -> None:
    script = _read("mathix.iss")
    assert "#define MathixVersion" in script
    assert mathix.__version__ not in script  # no copy of the version to forget to update
    assert "/DMathixVersion=" in _read("build.ps1")


def test_installer_and_zip_names_match_what_the_workflow_looks_for() -> None:
    workflow = (ROOT / ".github" / "workflows" / "windows.yml").read_text(encoding="utf-8")
    assert "OutputBaseFilename=Mathix-{#MathixVersion}-setup" in _read("mathix.iss")
    assert "Mathix-*-setup.exe" in workflow
    assert "-windows-portable.zip" in _read("build.ps1")
    assert "Mathix-*-windows-portable.zip" in workflow


def test_the_installer_needs_no_administrator() -> None:
    assert "PrivilegesRequired=lowest" in _read("mathix.iss")


def test_the_installer_packs_what_pyinstaller_writes() -> None:
    assert r"build\windows\dist\Mathix" in _read("mathix.iss")
    assert r"$work\dist" in _read("build.ps1")


def test_the_formula_renderer_imports_are_listed_for_pyinstaller() -> None:
    renderer = (ROOT / "src" / "mathix" / "math" / "rendering" / "renderer.py").read_text(
        encoding="utf-8"
    )
    spec = _read("mathix.spec")
    for name in re.findall(r'import_module\("([^"]+)"\)', renderer):
        if name != "matplotlib":
            assert f'"{name}"' in spec, name


def test_fonts_added_to_the_package_are_listed_as_data_files() -> None:
    import tomllib

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = pyproject["tool"]["setuptools"]["package-data"]["mathix"]
    assert "ui/resources/fonts/*.ttf" in patterns
