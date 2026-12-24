# SPDX-License-Identifier: GPL-3.0-only
"""Ctrl+E shows a read-only preview of the note and never changes the note or its file."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QMessageBox

from mathix.ui.windows.main_window import MainWindow

_NOTE = "# Title\n\nSome $x^2+1$ text.\n\n$$x = \\frac{-b}{2a}$$\n\n$$\\badcommand$$\n"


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


def _open(window: MainWindow, tmp_path: Path) -> Path:
    path = tmp_path / "note.md"
    path.write_text(_NOTE, encoding="utf-8")
    window._open_file(str(path))
    return path


def test_ctrl_e_with_no_note_does_nothing(window: MainWindow) -> None:
    window._toggle_preview()
    assert not window._preview_mode.is_active()


def test_toggle_shows_the_preview_and_comes_back(window: MainWindow, tmp_path: Path) -> None:
    _open(window, tmp_path)
    window._toggle_preview()
    assert window._preview_mode.is_active()
    assert "Title" in window.preview.toPlainText()
    window._toggle_preview()
    assert not window._preview_mode.is_active()


def test_preview_is_read_only(window: MainWindow) -> None:
    assert window.preview.isReadOnly()


def test_preview_never_changes_the_file_or_the_editor(window: MainWindow, tmp_path: Path) -> None:
    path = _open(window, tmp_path)
    before = path.read_bytes()
    window._toggle_preview()
    window._toggle_preview()
    assert window.editor.toPlainText() == _NOTE
    assert path.read_bytes() == before


def test_formulas_are_drawn_and_broken_ones_show_source(window: MainWindow, tmp_path: Path) -> None:
    _open(window, tmp_path)
    window._toggle_preview()
    text = window.preview.toPlainText()
    assert "\\badcommand" in text  # the failed formula shows its source
    assert "\\frac" not in text  # the good block formula is a picture


def test_returning_keeps_the_cursor_near_the_same_place(window: MainWindow, tmp_path: Path) -> None:
    path = tmp_path / "long.md"
    path.write_text("\n\n".join(f"Paragraph {i}" for i in range(300)), encoding="utf-8")
    window._open_file(str(path))
    window.resize(800, 500)
    window.show()
    QApplication.processEvents()
    total = len(window.editor.toPlainText())
    window.editor.verticalScrollBar().setValue(window.editor.verticalScrollBar().maximum() // 2)
    window._toggle_preview()
    QApplication.processEvents()
    window._toggle_preview()
    position = window.editor.textCursor().position()
    assert abs(position / total - 0.5) < 0.15
