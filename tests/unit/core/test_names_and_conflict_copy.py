# SPDX-License-Identifier: GPL-3.0-only
"""Safe names for notes and folders, and a translated conflict copy (audit 5.4, 5.5)."""

from __future__ import annotations

from pathlib import Path

import pytest

from mathix.core.disk_ops import sanitize_name, save_conflict_copy
from mathix.core.errors import NoteError
from mathix.i18n import DEFAULT_LANGUAGE, set_language


@pytest.fixture(autouse=True)
def _english_after() -> object:
    yield
    set_language(DEFAULT_LANGUAGE)


@pytest.mark.parametrize(
    "name",
    [
        "evil\u202egnp.md",  # right-to-left override: shows the name backwards
        "zero\u200bwidth",  # zero-width space (format character)
        "bell\x07",  # control character
        "two\nlines",
        "tab\there",
        "line sep",
        "bom\ufeffname",
    ],
)
def test_5_4_control_format_and_bidi_characters_are_rejected(name: str) -> None:
    with pytest.raises(NoteError):
        sanitize_name(name)


@pytest.mark.parametrize("char", list('<>:"|?*'))
def test_5_4_characters_that_windows_forbids_are_rejected(char: str) -> None:
    with pytest.raises(NoteError):
        sanitize_name(f"a{char}b")


@pytest.mark.parametrize(
    "name", ["CON", "con", "PRN", "AUX", "NUL", "COM1", "lpt9", "CON.md", "nul.txt", "Com3 "]
)
def test_5_4_windows_reserved_names_are_rejected(name: str) -> None:
    with pytest.raises(NoteError):
        sanitize_name(name)


@pytest.mark.parametrize("name", ["note.", "note "])  # a trailing dot is dropped by Windows
def test_5_4_trailing_dot_is_rejected(name: str) -> None:
    if name.endswith(" "):
        assert sanitize_name(name) == "note"  # plain spaces are trimmed, as before
    else:
        with pytest.raises(NoteError):
            sanitize_name(name)


@pytest.mark.parametrize(
    "name",
    ["Cálculo 1", "Álgebra linear", "日本語のノート", "notes (2)", "a-b_c", "CONSOLE", "x.y"],
)
def test_5_4_normal_names_still_work(name: str) -> None:
    assert sanitize_name(name) == name


def test_5_4_existing_rules_still_apply() -> None:
    for bad in ["", "   ", ".hidden", "a/b", "a\\b", "x" * 300]:
        with pytest.raises(NoteError):
            sanitize_name(bad)


@pytest.mark.parametrize(
    ("language", "word"),
    [("en", "conflict"), ("pt_BR", "conflito"), ("es", "conflicto"), ("de", "Konflikt")],
)
def test_5_5_the_conflict_copy_name_follows_the_language(
    tmp_path: Path, language: str, word: str
) -> None:
    set_language(language)
    note = tmp_path / "Limits.md"
    copy = save_conflict_copy(note, "text", stamp="2026-12-04 100000")
    assert copy.name == f"Limits ({word} 2026-12-04 100000).md"
    assert copy.read_text(encoding="utf-8") == "text"
