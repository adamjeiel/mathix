# SPDX-License-Identifier: GPL-3.0-only
"""The application-menu launcher: the text, the files, and the undo (nothing real is touched)."""

from __future__ import annotations

from pathlib import Path

import pytest

from mathix.platform.desktop_entry import (
    DESKTOP_FILE_NAME,
    ICON_SIZES,
    install_launcher,
    launcher_path,
    quote_exec_argument,
    render_desktop_entry,
    uninstall_launcher,
)


@pytest.fixture
def icons(tmp_path: Path) -> dict[int, Path]:
    files = {}
    for size in (32, 256):
        image = tmp_path / f"source-{size}.png"
        image.write_bytes(b"\x89PNG fake " + str(size).encode())
        files[size] = image
    return files


def test_entry_has_the_keys_a_desktop_needs() -> None:
    text = render_desktop_entry(["/usr/bin/python3", "-m", "mathix"])
    lines = text.splitlines()
    assert lines[0] == "[Desktop Entry]"
    for wanted in ("Type=Application", "Name=Mathix", "Icon=mathix", "Terminal=false"):
        assert wanted in lines
    assert "Exec=/usr/bin/python3 -m mathix %f" in lines
    assert any(line.startswith("Categories=") and line.endswith(";") for line in lines)


def test_entry_is_translated_for_the_four_languages() -> None:
    text = render_desktop_entry(["mathix"])
    for code in ("pt_BR", "es", "de"):
        assert f"Comment[{code}]=" in text
        assert f"GenericName[{code}]=" in text


@pytest.mark.parametrize(
    ("argument", "expected"),
    [
        ("plain", "plain"),
        ("/home/ana/.venv/bin/python", "/home/ana/.venv/bin/python"),
        ("/home/ana/My Files/python", '"/home/ana/My Files/python"'),
        ("100%", "100%%"),
        ('say "hi"', '"say \\"hi\\""'),
        ("a$b", '"a\\$b"'),
    ],
)
def test_exec_arguments_are_quoted_for_the_specification(argument: str, expected: str) -> None:
    assert quote_exec_argument(argument) == expected


def test_install_writes_the_launcher_and_the_icons(tmp_path: Path, icons: dict[int, Path]) -> None:
    home = tmp_path / "share"
    written = install_launcher(["python3", "-m", "mathix"], icons, home, refresh=False)
    assert launcher_path(home) == home / "applications" / DESKTOP_FILE_NAME
    assert launcher_path(home).read_text(encoding="utf-8").startswith("[Desktop Entry]")
    for size, source in icons.items():
        target = home / "icons" / "hicolor" / f"{size}x{size}" / "apps" / "mathix.png"
        assert target.read_bytes() == source.read_bytes()
    assert len(written) == 1 + len(icons)


def test_install_twice_is_harmless(tmp_path: Path, icons: dict[int, Path]) -> None:
    home = tmp_path / "share"
    install_launcher(["python3"], icons, home, refresh=False)
    install_launcher(["python3", "-m", "mathix"], icons, home, refresh=False)
    assert "Exec=python3 -m mathix" in launcher_path(home).read_text(encoding="utf-8")


def test_uninstall_removes_only_what_install_wrote(tmp_path: Path, icons: dict[int, Path]) -> None:
    home = tmp_path / "share"
    other = home / "applications" / "other.desktop"
    other.parent.mkdir(parents=True)
    other.write_text("keep me", encoding="utf-8")
    install_launcher(["python3"], icons, home, refresh=False)
    removed = uninstall_launcher(ICON_SIZES, home, refresh=False)
    assert len(removed) == 1 + len(icons)
    assert not launcher_path(home).exists()
    assert other.read_text(encoding="utf-8") == "keep me"


def test_uninstall_when_nothing_is_installed(tmp_path: Path) -> None:
    assert uninstall_launcher(ICON_SIZES, tmp_path, refresh=False) == []


def test_entry_offers_markdown_files_to_open_with_mathix() -> None:
    lines = render_desktop_entry(["mathix"]).splitlines()
    assert "MimeType=text/markdown;text/x-markdown;" in lines
    assert "Exec=mathix %f" in lines
