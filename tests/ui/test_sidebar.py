# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for the application Sidebar panel."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtWidgets import QApplication

    from mathix.ui.panels.sidebar import SidebarPanel

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 required for Sidebar tests")
class TestSidebarPanel(unittest.TestCase):
    def test_sidebar_initial_visibility(self):
        """SidebarPanel must be visible when shown."""
        QApplication.instance() or QApplication(sys.argv)
        sidebar = SidebarPanel()
        sidebar.show()

        self.assertTrue(sidebar.isVisible())

        sidebar.deleteLater()


def test_5_2_enter_on_a_note_opens_it_once(tmp_path) -> None:
    """Keyboard activation opens the note, and click + activate together open it once."""
    import pytest

    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    from mathix.core.models import Library
    from mathix.ui.panels.sidebar import SidebarPanel

    QApplication.instance() or QApplication([])
    note = tmp_path / "a.md"
    note.write_text("x", encoding="utf-8")
    panel = SidebarPanel()
    panel.set_library(Library.create(name="L", root_path=tmp_path))
    opened: list[str] = []
    panel.file_selected.connect(opened.append)
    model = panel._fs_model
    assert model is not None
    index = model.index(str(note))

    panel._tree_view.activated.emit(index)
    assert opened == [str(note)]
    panel._tree_view.clicked.emit(index)  # the same user action seen as a click too
    assert opened == [str(note)]
