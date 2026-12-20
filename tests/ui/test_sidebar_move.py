# SPDX-License-Identifier: GPL-3.0-only
"""Drag and drop in the sidebar: dropping asks for a move, and the window moves safely."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QApplication

from mathix.core.models import Library
from mathix.ui.panels.sidebar import SidebarPanel
from mathix.ui.windows.main_window import MainWindow


def _drop(panel: SidebarPanel, paths: list[Path], at: QPointF) -> None:
    """Send the tree a drop of ``paths`` at ``at`` (viewport coordinates)."""
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(path)) for path in paths])
    event = QDropEvent(
        at,
        Qt.DropAction.MoveAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    panel._tree_view.dropEvent(event)


@pytest.fixture
def library(tmp_path: Path) -> Path:
    (tmp_path / "Algebra").mkdir()
    (tmp_path / "Anexos").mkdir()
    (tmp_path / "Anexos" / "a.png").write_bytes(b"png")
    (tmp_path / "Aula.md").write_text("# Aula\n\n![](Anexos/a.png)\n", encoding="utf-8")
    return tmp_path


def test_dropping_on_a_folder_asks_to_move_into_it(qtbot, library: Path) -> None:
    panel = SidebarPanel()
    qtbot.addWidget(panel)
    panel.resize(300, 400)
    panel.show()
    panel.set_library(Library.create(name="L", root_path=library))
    model = panel._fs_model
    assert model is not None
    qtbot.waitUntil(lambda: model.index(str(library / "Algebra")).isValid(), timeout=5000)
    asked: list[tuple[list[str], str]] = []
    panel.move_requested.connect(lambda paths, folder: asked.append((paths, folder)))

    rect = panel._tree_view.visualRect(model.index(str(library / "Algebra")))
    _drop(panel, [library / "Aula.md"], QPointF(rect.center()))

    assert asked == [([str(library / "Aula.md")], str(library / "Algebra"))]
    # The sidebar only asks: nothing was moved on disk by the drop itself.
    assert (library / "Aula.md").is_file()


def test_dropping_on_empty_space_asks_for_the_library_root(qtbot, library: Path) -> None:
    panel = SidebarPanel()
    qtbot.addWidget(panel)
    panel.resize(300, 400)
    panel.show()
    panel.set_library(Library.create(name="L", root_path=library))
    model = panel._fs_model
    assert model is not None
    qtbot.waitUntil(lambda: model.index(str(library / "Algebra")).isValid(), timeout=5000)
    asked: list[tuple[list[str], str]] = []
    panel.move_requested.connect(lambda paths, folder: asked.append((paths, folder)))

    _drop(panel, [library / "Algebra" / "x.md"], QPointF(10, 380))  # far below every row

    assert asked == [([str(library / "Algebra" / "x.md")], str(library))]


def test_dropping_something_that_is_not_a_file_asks_for_nothing(qtbot, library: Path) -> None:
    panel = SidebarPanel()
    qtbot.addWidget(panel)
    panel.set_library(Library.create(name="L", root_path=library))
    asked: list[object] = []
    panel.move_requested.connect(lambda *args: asked.append(args))
    mime = QMimeData()
    mime.setText("just text")
    event = QDropEvent(
        QPointF(5, 5),
        Qt.DropAction.MoveAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    panel._tree_view.dropEvent(event)
    assert asked == []


@pytest.fixture
def window(library: Path):
    QApplication.instance() or QApplication([])
    instance = MainWindow()
    instance._settings = replace(instance._settings, relink_images_on_move=True)  # allowed
    instance._current_library = Library.create(name="L", root_path=library)
    yield instance
    instance.deleteLater()


def test_window_moves_a_closed_note_and_keeps_its_picture(
    window: MainWindow, library: Path
) -> None:
    window._move_entries([str(library / "Aula.md")], str(library / "Algebra"))

    moved = library / "Algebra" / "Aula.md"
    assert moved.is_file()
    assert not (library / "Aula.md").exists()
    assert "![](../Anexos/a.png)" in moved.read_text(encoding="utf-8")


def test_window_follows_the_open_note_and_reloads_fixed_links(
    window: MainWindow, library: Path
) -> None:
    window._open_file(str(library / "Aula.md"))

    window._move_entries([str(library / "Aula.md")], str(library / "Algebra"))

    moved = library / "Algebra" / "Aula.md"
    assert window._current_note_path == moved
    # The editor shows the rewritten link, so a later autosave can not undo the fix.
    assert "(../Anexos/a.png)" in window.editor.toPlainText()
    assert "Aula.md" in window.windowTitle()


def test_window_reports_a_clash_and_changes_nothing(
    window: MainWindow, library: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (library / "Algebra" / "Aula.md").write_text("other", encoding="utf-8")
    shown: list[str] = []
    monkeypatch.setattr(
        "mathix.ui.windows.main_window.QMessageBox.warning",
        lambda *args, **kwargs: shown.append(str(args[2])),
    )

    window._move_entries([str(library / "Aula.md")], str(library / "Algebra"))

    assert len(shown) == 1
    assert (library / "Aula.md").is_file()
    assert (library / "Algebra" / "Aula.md").read_text(encoding="utf-8") == "other"


def test_a_folder_dragged_together_with_its_child_moves_once(
    window: MainWindow, library: Path
) -> None:
    (library / "Calculo").mkdir()
    (library / "Calculo" / "n.md").write_text("n", encoding="utf-8")

    window._move_entries(
        [str(library / "Calculo"), str(library / "Calculo" / "n.md")], str(library / "Algebra")
    )

    assert (library / "Algebra" / "Calculo" / "n.md").is_file()


def test_without_permission_a_moved_note_is_left_exactly_as_it_was(
    window: MainWindow, library: Path
) -> None:
    window._settings = replace(window._settings, relink_images_on_move=False)
    before = (library / "Aula.md").read_text(encoding="utf-8")

    window._move_entries([str(library / "Aula.md")], str(library / "Algebra"))

    moved = library / "Algebra" / "Aula.md"
    assert moved.read_text(encoding="utf-8") == before  # byte for byte
    assert "left as they were" in window.statusBar().currentMessage()  # and the user is told why
