# SPDX-License-Identifier: GPL-3.0-only
"""Last open note, command-line note and find counting (no Qt)."""

from __future__ import annotations

from pathlib import Path

import pytest

from mathix.editor.find import count_matches
from mathix.platform.cli_args import note_argument
from mathix.platform.paths import config_dir
from mathix.platform.session import is_inside, load_last_note, save_last_note


@pytest.fixture(autouse=True)
def _clean_session() -> None:
    (config_dir() / "session.json").unlink(missing_ok=True)


def test_nothing_remembered_at_first() -> None:
    assert load_last_note() is None


def test_last_note_round_trip(tmp_path: Path) -> None:
    note = tmp_path / "a.md"
    save_last_note(note)
    assert load_last_note() == note
    save_last_note(None)
    assert load_last_note() is None


@pytest.mark.parametrize("content", ["not json", "[]", '{"last_note": 3}', '{"last_note": ""}', ""])
def test_damaged_session_file_is_ignored(content: str) -> None:
    config_dir().mkdir(parents=True, exist_ok=True)
    (config_dir() / "session.json").write_text(content, encoding="utf-8")
    assert load_last_note() is None


def test_is_inside_only_for_existing_files_under_the_folder(tmp_path: Path) -> None:
    lib = tmp_path / "lib"
    lib.mkdir()
    inside = lib / "n.md"
    inside.write_text("x", encoding="utf-8")
    outside = tmp_path / "o.md"
    outside.write_text("x", encoding="utf-8")
    assert is_inside(inside, lib)
    assert not is_inside(outside, lib)
    assert not is_inside(lib / "missing.md", lib)
    assert not is_inside(lib / ".." / "o.md", lib)


def test_note_argument_picks_the_first_existing_markdown_file(tmp_path: Path) -> None:
    note = tmp_path / "n.md"
    note.write_text("x", encoding="utf-8")
    text = tmp_path / "t.txt"
    text.write_text("x", encoding="utf-8")
    assert note_argument(["mathix", str(note)]) == note.resolve()
    assert note_argument(["mathix", "--headless", str(text), str(note)]) == note.resolve()
    assert note_argument(["mathix", str(tmp_path / "missing.md")]) is None
    assert note_argument(["mathix"]) is None
    assert note_argument([]) is None


def test_note_argument_accepts_uppercase_suffix(tmp_path: Path) -> None:
    note = tmp_path / "N.MD"
    note.write_text("x", encoding="utf-8")
    assert note_argument(["mathix", str(note)]) == note.resolve()


@pytest.mark.parametrize(
    ("text", "query", "expected"),
    [("a A a", "a", 3), ("Olá olá", "OLÁ", 2), ("abc", "", 0), ("abc", "z", 0), ("aaa", "aa", 1)],
)
def test_count_matches(text: str, query: str, expected: int) -> None:
    assert count_matches(text, query) == expected
