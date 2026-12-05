# SPDX-License-Identifier: GPL-3.0-only
"""The strip of line numbers shown to the left of the editor."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QSize
from PySide6.QtGui import QPaintEvent
from PySide6.QtWidgets import QWidget

if TYPE_CHECKING:
    from mathix.editor.widgets.markdown_editor import MarkdownEditor


class LineNumberArea(QWidget):
    """Widget displaying line numbers to the left of the editor."""

    def __init__(self, editor: MarkdownEditor) -> None:
        super().__init__(editor)
        self._editor = editor

    def sizeHint(self) -> QSize:
        return QSize(self._editor.line_number_area_width(), 0)

    def paintEvent(self, event: QPaintEvent) -> None:
        self._editor.line_number_area_paint_event(event)
