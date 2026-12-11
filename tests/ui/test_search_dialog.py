# SPDX-License-Identifier: GPL-3.0-only
"""The search window finds text in the notes and reports the one the user opens."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from mathix.ui.dialogs.search_dialog import SearchDialog


@pytest.fixture
def app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _wait_for_results(app: QApplication, dialog: SearchDialog) -> None:
    thread = dialog._thread
    assert thread is not None
    thread.wait(5000)
    app.processEvents()


def test_a_query_lists_the_matching_lines_and_opening_one_reports_it(
    app: QApplication, tmp_path: Path
) -> None:
    (tmp_path / "a.md").write_text("nada\nintegral de Gauss\n", encoding="utf-8")
    dialog = SearchDialog()
    opened: list[tuple[str, int]] = []
    dialog.open_requested.connect(lambda path, line: opened.append((path, line)))
    dialog.open_for(tmp_path, "integral")
    _wait_for_results(app, dialog)
    assert dialog._results.count() == 1
    dialog._open_first_or_current()
    assert opened == [(str(tmp_path / "a.md"), 2)]


def test_a_too_short_query_shows_a_hint_and_no_results(app: QApplication, tmp_path: Path) -> None:
    dialog = SearchDialog()
    dialog.open_for(tmp_path, "x")
    assert dialog._results.count() == 0
    assert dialog._status.text() != ""


def test_the_image_viewer_opens_an_image_and_refuses_a_broken_file(
    app: QApplication, tmp_path: Path
) -> None:
    from PySide6.QtGui import QColor, QImage

    from mathix.ui.widgets.image_viewer import ImageViewer

    good = tmp_path / "a.png"
    image = QImage(40, 20, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    assert image.save(str(good))
    bad = tmp_path / "b.png"
    bad.write_bytes(b"not an image")
    viewer = ImageViewer()
    assert viewer.show_image(good) is True
    assert viewer.windowTitle() == "a.png"
    assert viewer.show_image(bad) is False
    assert viewer.windowTitle() == "a.png"  # still showing the last good image
