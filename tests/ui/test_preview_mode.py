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


def test_ctrl_e_in_the_editor_never_types_a_letter(window: MainWindow, tmp_path: Path) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    _open(window, tmp_path)
    window.show()
    window.editor.setFocus()
    QTest.keyClick(window.editor, Qt.Key.Key_E, Qt.KeyboardModifier.ControlModifier)
    assert window.editor.toPlainText() == _NOTE


def test_clicking_the_preview_goes_back_to_the_editor_at_that_spot(
    window: MainWindow, tmp_path: Path
) -> None:
    from PySide6.QtCore import QPoint

    path = tmp_path / "words.md"
    path.write_text("# Title\n\nalpha beta gamma\n\ndelta epsilon zeta\n", encoding="utf-8")
    window._open_file(str(path))
    window.resize(900, 600)
    window.show()
    window._toggle_preview()
    QApplication.processEvents()
    spot = window.preview.cursorRect(_cursor_at(window, "epsilon")).center()
    window.preview.edit_requested.emit(window.preview.source_index_at(QPoint(spot.x(), spot.y())))
    assert not window._preview_mode.is_active()
    position = window.editor.textCursor().position()
    assert window.editor.toPlainText()[position - 3 : position + 3].startswith("eps") or (
        "epsilon" in window.editor.toPlainText()[position - 7 : position + 7]
    )


def test_click_to_edit_can_be_turned_off(window: MainWindow, tmp_path: Path) -> None:
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    _open(window, tmp_path)
    window.resize(900, 600)
    window.show()
    window.preview.click_to_edit = False
    window._toggle_preview()
    QApplication.processEvents()
    QTest.mouseClick(window.preview.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(60, 60))
    assert window._preview_mode.is_active()
    window.preview.click_to_edit = True
    QTest.mouseClick(window.preview.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(60, 60))
    assert not window._preview_mode.is_active()


def _cursor_at(window: MainWindow, word: str):  # type: ignore[no-untyped-def]
    cursor = window.preview.document().find(word)
    return cursor


def test_images_of_the_library_are_shown_and_never_make_the_page_scroll_sideways(
    window: MainWindow, tmp_path: Path
) -> None:
    from PySide6.QtGui import QColor, QImage, QTextCursor

    (tmp_path / "Anexos").mkdir()
    picture = QImage(3000, 100, QImage.Format.Format_RGB32)
    picture.fill(QColor(200, 0, 0))
    picture.save(str(tmp_path / "Anexos" / "wide.png"))
    note = tmp_path / "n.md"
    note.write_text("![wide](Anexos/wide.png)\n\n![web](https://example.com/x.png)\n")
    window._open_file(str(note))
    window.resize(900, 600)
    window.show()
    window._toggle_preview()
    QApplication.processEvents()
    assert window.preview.horizontalScrollBar().maximum() == 0
    text = window.preview.toPlainText()
    assert "web" in text  # a web image is not loaded: its name is shown instead
    cursor = QTextCursor(window.preview.document())
    assert any(
        c.charFormat().isImageFormat() for c in (_step(cursor, i) for i in range(len(text) + 2))
    )


def _step(cursor, i):  # type: ignore[no-untyped-def]
    cursor.setPosition(i)
    return cursor


def test_scrolling_to_the_end_of_the_preview_stays_there(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from PySide6.QtGui import QColor, QImage
    from PySide6.QtTest import QTest

    from mathix.ui.widgets.note_preview import NotePreview

    (tmp_path / "Anexos").mkdir()
    picture = QImage(1920, 1080, QImage.Format.Format_RGB32)
    picture.fill(QColor(220, 230, 245))
    picture.save(str(tmp_path / "Anexos" / "shot.png"))
    note = tmp_path / "long.md"
    note.write_text("# T\n\n" + "line\n\n" * 20 + "![](Anexos/shot.png)\n", encoding="utf-8")
    window._open_file(str(note))
    window.resize(1000, 600)
    window.show()
    window._toggle_preview()
    QTest.qWait(300)
    redraws = []
    original = NotePreview._rebuild
    monkeypatch.setattr(
        NotePreview, "_rebuild", lambda self, *a, **k: (redraws.append(1), original(self, *a, **k))
    )
    bar = window.preview.verticalScrollBar()
    seen = []
    for _ in range(15):
        bar.setValue(bar.value() + 150)
        QTest.qWait(60)
        seen.append(bar.value())
    assert seen == sorted(seen)  # never jumps back up
    assert not redraws  # scrolling must not redraw the page
