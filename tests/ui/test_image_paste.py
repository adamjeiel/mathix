# SPDX-License-Identifier: GPL-3.0-only
"""Pasting an image into the editor writes a link and asks for the file to be saved."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QMimeData, QUrl
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from mathix.editor.widgets import MarkdownEditor


@pytest.fixture
def app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _image() -> QImage:
    image = QImage(4, 4, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    return image


def test_a_pasted_image_becomes_a_link(app: QApplication) -> None:
    editor = MarkdownEditor()
    received: list[object] = []

    def saver(payload: object) -> str:
        received.append(payload)
        return "Anexos/a.png"

    editor.set_attachment_saver(saver)  # type: ignore[arg-type]
    mime = QMimeData()
    mime.setImageData(_image())
    editor.insertFromMimeData(mime)
    assert editor.toPlainText() == "![](Anexos/a.png)"
    assert isinstance(received[0], bytes) and received[0].startswith(b"\x89PNG")


def test_pasted_image_files_become_links(app: QApplication, tmp_path: Path) -> None:
    editor = MarkdownEditor()
    files = [tmp_path / "a.png", tmp_path / "b.png"]
    editor.set_attachment_saver(lambda path: f"Anexos/{Path(str(path)).name}")
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(file)) for file in files])
    editor.insertFromMimeData(mime)
    assert editor.toPlainText() == "![](Anexos/a.png)\n![](Anexos/b.png)"


def test_text_is_still_pasted_as_text(app: QApplication) -> None:
    editor = MarkdownEditor()
    editor.set_attachment_saver(lambda _payload: "Anexos/a.png")
    mime = QMimeData()
    mime.setText("olá")
    editor.insertFromMimeData(mime)
    assert editor.toPlainText() == "olá"


def test_without_a_saver_nothing_changes(app: QApplication) -> None:
    editor = MarkdownEditor()
    mime = QMimeData()
    mime.setImageData(_image())
    editor.insertFromMimeData(mime)
    assert editor.toPlainText() == ""


def test_a_refused_attachment_inserts_nothing(app: QApplication) -> None:
    editor = MarkdownEditor()
    editor.set_attachment_saver(lambda _payload: None)
    mime = QMimeData()
    mime.setImageData(_image())
    editor.insertFromMimeData(mime)
    assert editor.toPlainText() == ""
