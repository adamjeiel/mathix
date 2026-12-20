# SPDX-License-Identifier: GPL-3.0-only
"""The formula card must not crash while its editor is being destroyed with the window.

Qt still sends events to an event filter during the destruction of the widget it watches.
Touching the already-deleted editor then raised "Internal C++ object already deleted" (seen in
the terminal when closing the app, and in tests that happened to run afterwards).
"""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

import shiboken6
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QWidget

from mathix.editor.widgets import MarkdownEditor
from mathix.ui.widgets.formula_popup_controller import FormulaPopupController


def test_the_event_filter_ignores_events_once_the_editor_is_gone() -> None:
    QApplication.instance() or QApplication([])
    editor = MarkdownEditor()
    controller = FormulaPopupController(editor)
    stranger = QWidget()
    shiboken6.delete(editor)  # the editor and, with it, the controller are destroyed

    assert controller.eventFilter(stranger, QEvent(QEvent.Type.Leave)) is False
    stranger.deleteLater()
