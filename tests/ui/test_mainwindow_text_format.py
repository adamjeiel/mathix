# SPDX-License-Identifier: GPL-3.0-only
"""Renaming, moving or a failed operation must keep the note's CRLF endings and BOM."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QMessageBox

from mathix.core.errors import NoteError
from mathix.ui.windows import file_actions
from mathix.ui.windows.main_window import MainWindow

_BOM = b"\xef\xbb\xbf"
_ORIGINAL = _BOM + b"first\r\nsecond\r\n"
_EDITED = _BOM + b"first\r\nsecond\r\nthird\r\n"


@pytest.fixture
def window(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[MainWindow]:
    QApplication.instance() or QApplication([])
    instance = MainWindow()
    monkeypatch.setattr(instance, "_library_root", lambda: tmp_path)
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a, **k: None))
    yield instance
    instance._words_timer.stop()
    instance._backup_timer.stop()
    instance.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def _open(window: MainWindow, path: Path, content: bytes = _ORIGINAL) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(content)
    window._open_file(str(path))


def _edit_and_save(window: MainWindow) -> None:
    window.editor.setPlainText("first\nsecond\nthird\n")
    window._autosave.on_edited()
    assert window._autosave.save_immediately()


def test_rename_keeps_crlf_and_bom(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _open(window, tmp_path / "note.md")
    monkeypatch.setattr(window, "_ask_name", lambda *a, **k: "renamed")

    window._rename_entry(str(tmp_path / "note.md"))
    _edit_and_save(window)

    assert (tmp_path / "renamed.md").read_bytes() == _EDITED


def test_move_keeps_crlf_and_bom(window: MainWindow, tmp_path: Path) -> None:
    (tmp_path / "folder").mkdir()
    _open(window, tmp_path / "note.md")

    window._move_entries([str(tmp_path / "note.md")], str(tmp_path / "folder"))
    _edit_and_save(window)

    assert (tmp_path / "folder" / "note.md").read_bytes() == _EDITED


@pytest.mark.parametrize("operation", ["move_entry", "trash_entry"])
def test_failed_operation_reattaches_with_the_same_format(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    def fail(*args: object, **kwargs: object) -> None:
        raise NoteError("no")

    note = tmp_path / "note.md"
    (tmp_path / "folder").mkdir()
    _open(window, note)
    monkeypatch.setattr(file_actions, operation, fail)
    monkeypatch.setattr(
        QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
    )

    if operation == "move_entry":
        window._move_entries([str(note)], str(tmp_path / "folder"))
    else:
        window._delete_entry(str(note))
    _edit_and_save(window)

    assert note.read_bytes() == _EDITED


@pytest.mark.parametrize("relink", [True, False])
def test_move_with_an_image_link_keeps_crlf_and_bom(
    window: MainWindow, tmp_path: Path, relink: bool
) -> None:
    (tmp_path / "a.png").write_bytes(b"png")
    (tmp_path / "folder").mkdir()
    _open(window, tmp_path / "note.md", _BOM + b"![a](a.png)\r\nend\r\n")
    window._settings = replace(window._settings, relink_images_on_move=relink)

    window._move_entries([str(tmp_path / "note.md")], str(tmp_path / "folder"))

    link = b"../a.png" if relink else b"a.png"
    moved = tmp_path / "folder" / "note.md"
    assert moved.read_bytes() == _BOM + b"![a](" + link + b")\r\nend\r\n"
    assert window._autosave.text_format.newline == "\r\n"
    assert window._autosave.text_format.bom
