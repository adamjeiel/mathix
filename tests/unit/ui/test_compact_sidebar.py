# SPDX-License-Identifier: GPL-3.0-only
"""Tests for the floating (compact) sidebar."""

from __future__ import annotations

import sys
import unittest
from unittest import mock

try:
    from PySide6.QtWidgets import QApplication, QPlainTextEdit, QWidget

    from mathix.ui.widgets.compact_sidebar import SIDEBAR_WIDTH, CompactSidebarHost

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestCompactSidebar(unittest.TestCase):
    def setUp(self) -> None:
        QApplication.instance() or QApplication(sys.argv)
        self.editor = QPlainTextEdit()
        self.sidebar = QWidget()
        self.host = CompactSidebarHost(self.editor, self.sidebar)
        self.host.set_animated(False)
        self.host.resize(900, 600)
        self.host.show()

    def tearDown(self) -> None:
        self.host.close()
        self.host.deleteLater()

    def test_starts_hidden_and_editor_uses_full_width(self) -> None:
        self.assertFalse(self.host.is_sidebar_shown())
        self.assertFalse(self.sidebar.isVisible())
        self.assertEqual(self.editor.x(), 0)  # the sidebar never pushes the editor

    def test_show_floats_over_the_editor(self) -> None:
        self.host.show_sidebar()
        self.assertTrue(self.sidebar.isVisible())
        self.assertEqual(self.sidebar.x(), 0)
        self.assertEqual(self.sidebar.width(), SIDEBAR_WIDTH)
        self.assertEqual(self.editor.x(), 0)  # editor did not move

    def test_hide_and_toggle(self) -> None:
        self.host.show_sidebar()
        self.host.hide_sidebar()
        self.assertFalse(self.sidebar.isVisible())
        self.host.toggle_sidebar()
        self.assertTrue(self.host.is_sidebar_shown())
        self.host.toggle_sidebar()
        self.assertFalse(self.host.is_sidebar_shown())

    def test_request_hide_hides_when_mouse_is_elsewhere(self) -> None:
        self.host.show_sidebar()
        self.host.request_hide(10)
        self.assertTrue(self.host._hide_timer.isActive())
        # What the timer runs. A headless screen may park the pointer over the sidebar (and
        # send "pointer entered" events that cancel the timer), so the timer itself is not
        # waited for and the pointer is declared to be elsewhere.
        with mock.patch.object(self.host._sidebar, "underMouse", return_value=False):
            self.host._hide_if_nobody_is_using_it()
        self.assertFalse(self.host.is_sidebar_shown())

    def test_sidebar_follows_window_height(self) -> None:
        self.host.show_sidebar()
        self.host.resize(900, 400)
        self.assertEqual(self.sidebar.height(), 400)


if __name__ == "__main__":
    unittest.main()
