# SPDX-License-Identifier: GPL-3.0-only
"""Autosave must never throw away text the user typed (audit 1.1 and 1.2)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from mathix.editor.autosave import AutosaveService
from mathix.platform.atomic_write import AtomicWriteError
from mathix.platform.text_file import TextFormat


def _failing_write(*args: Any, **kwargs: Any) -> None:
    raise AtomicWriteError("disk full")


@pytest.fixture
def service() -> Iterator[AutosaveService]:
    QApplication.instance() or QApplication([])
    instance = AutosaveService(debounce_ms=50)
    yield instance
    instance.deleteLater()


def test_failed_flush_keeps_the_text_and_the_old_target(
    service: AutosaveService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first, second = tmp_path / "a.md", tmp_path / "b.md"
    first.write_text("old\n")
    second.write_text("other\n")
    service.set_target(first)
    service.on_content_changed("text typed by the user")
    monkeypatch.setattr("mathix.editor.autosave.write_text_file", _failing_write)

    switched = service.set_target(second)

    assert switched is False
    assert service.target_path == first
    assert service.pending_content == "text typed by the user"
    assert service.is_dirty is True


def test_set_target_to_none_also_refuses_when_the_flush_fails(
    service: AutosaveService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    note = tmp_path / "a.md"
    note.write_text("old\n")
    service.set_target(note)
    service.on_content_changed("typed")
    monkeypatch.setattr("mathix.editor.autosave.write_text_file", _failing_write)

    assert service.set_target(None) is False
    assert service.pending_content == "typed"


def test_switch_happens_after_a_successful_flush(service: AutosaveService, tmp_path: Path) -> None:
    first, second = tmp_path / "a.md", tmp_path / "b.md"
    first.write_text("old\n")
    second.write_text("other\n")
    service.set_target(first)
    service.on_content_changed("new text\n")

    assert service.set_target(second) is True

    assert first.read_text() == "new text\n"
    assert service.target_path == second
    assert service.pending_content is None
    assert service.is_dirty is False


def test_pending_conflict_blocks_the_switch_and_keeps_the_text(
    service: AutosaveService, tmp_path: Path
) -> None:
    first, second = tmp_path / "a.md", tmp_path / "b.md"
    first.write_text("old\n")
    second.write_text("other\n")
    service.set_target(first)
    service.on_content_changed("mine")
    first.write_text("somebody else changed this file, and it is longer now\n")
    seen: list[Path] = []
    service.external_change_detected.connect(seen.append)  # nobody decides here

    switched = service.set_target(second)

    assert switched is False
    assert seen == [first]
    assert service.has_conflict is True
    assert service.pending_content == "mine"
    assert service.target_path == first
    assert first.read_text().startswith("somebody else")  # disk untouched


def test_saving_keeps_the_note_line_endings_and_bom(
    service: AutosaveService, tmp_path: Path
) -> None:
    note = tmp_path / "a.md"
    note.write_bytes(b"\xef\xbb\xbfline one\r\nline two\r\n")
    service.set_target(note, TextFormat(newline="\r\n", bom=True))
    service.on_content_changed("line 1\nline two\n")

    assert service.save_immediately() is True

    assert note.read_bytes() == b"\xef\xbb\xbfline 1\r\nline two\r\n"


def test_the_format_survives_a_retarget_when_it_is_passed_again(
    service: AutosaveService, tmp_path: Path
) -> None:
    note, renamed = tmp_path / "a.md", tmp_path / "b.md"
    note.write_bytes(b"x\r\n")
    service.set_target(note, TextFormat(newline="\r\n"))
    fmt = service.text_format
    note.rename(renamed)
    service.set_target(renamed, fmt)
    service.on_content_changed("y\n")
    service.save_immediately()
    assert renamed.read_bytes() == b"y\r\n"


def test_a_bad_interval_in_the_config_is_clamped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from mathix.platform import config

    QApplication.instance() or QApplication([])
    monkeypatch.setattr(config, "config_dir", lambda: tmp_path)
    (tmp_path / "config.json").write_text('{"autosave_interval_ms": 0}', encoding="utf-8")
    created = AutosaveService()
    assert created._timer.interval() == 500
    created.deleteLater()
