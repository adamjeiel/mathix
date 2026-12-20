# SPDX-License-Identifier: GPL-3.0-only
"""Dragging the sidebar's right edge changes its width, within limits, and is remembered."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QPlainTextEdit, QWidget

    from mathix.ui.widgets.compact_sidebar import (
        MAX_SIDEBAR_WIDTH,
        MIN_SIDEBAR_WIDTH,
        SIDEBAR_WIDTH,
        CompactSidebarHost,
    )

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False

from mathix.platform.settings import Settings, settings_from_dict, settings_to_dict


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestSidebarResize(unittest.TestCase):
    def setUp(self) -> None:
        QApplication.instance() or QApplication(sys.argv)
        self.editor = QPlainTextEdit()
        self.sidebar = QWidget()
        self.host = CompactSidebarHost(self.editor, self.sidebar)
        self.host.set_animated(False)
        self.host.resize(1000, 600)
        self.host.show()
        self.host.show_sidebar(animated=False)

    def tearDown(self) -> None:
        self.host.close()
        self.host.deleteLater()

    def _drag_handle_to(self, x: int) -> None:
        """Press the handle, move the pointer to ``x`` (in the host) and release."""
        handle = self.host._handle
        QTest.mousePress(handle, Qt.MouseButton.LeftButton, pos=QPoint(2, 100))
        # The handle reads the global pointer position, so move it with a real mouse event.
        target = handle.mapFromGlobal(self.host.mapToGlobal(QPoint(x, 100)))
        QTest.mouseMove(handle, target)
        QTest.mouseRelease(handle, Qt.MouseButton.LeftButton, pos=target)

    def test_the_handle_is_visible_on_the_sidebar_edge_with_a_resize_cursor(self) -> None:
        handle = self.host._handle
        self.assertTrue(handle.isVisible())
        self.assertEqual(handle.cursor().shape(), Qt.CursorShape.SplitHCursor)
        self.assertLessEqual(abs(handle.geometry().center().x() - SIDEBAR_WIDTH), 3)

    def test_the_handle_is_hidden_while_the_sidebar_is_hidden(self) -> None:
        self.host.hide_sidebar(animated=False)
        self.assertFalse(self.host._handle.isVisible())

    def test_dragging_changes_the_width_and_reports_it_once(self) -> None:
        reported: list[int] = []
        self.host.width_changed.connect(reported.append)
        self._drag_handle_to(400)
        self.assertEqual(self.sidebar.width(), 400)
        self.assertEqual(self.host.sidebar_width(), 400)
        self.assertEqual(reported, [400])  # only on release, not on every pixel

    def test_width_stays_between_the_limits(self) -> None:
        self.host.set_sidebar_width(10)
        self.assertEqual(self.host.sidebar_width(), MIN_SIDEBAR_WIDTH)
        self.host.set_sidebar_width(5000)
        self.assertEqual(self.host.sidebar_width(), MAX_SIDEBAR_WIDTH)

    def test_hidden_sidebar_stays_off_screen_after_a_resize(self) -> None:
        self.host.hide_sidebar(animated=False)
        self.host.set_sidebar_width(350)
        self.assertEqual(self.sidebar.geometry().right() + 1, 0)

    def test_fixed_sidebar_makes_room_for_itself_when_resized(self) -> None:
        self.host.set_compact(False)  # always visible next to the editor
        self.host.set_sidebar_width(360)
        self.assertEqual(self.host.layout().contentsMargins().left(), 360)

    def test_the_sidebar_does_not_slide_out_while_it_is_being_dragged(self) -> None:
        self.host.request_hide(50)
        self.host._on_handle_dragged(320)
        QTest.qWait(150)
        self.assertTrue(self.host.is_sidebar_shown())


class TestSidebarWidthSetting(unittest.TestCase):
    def test_default_is_the_classic_width(self) -> None:
        self.assertEqual(Settings().sidebar_width, 280)

    def test_survives_a_round_trip_through_the_config(self) -> None:
        saved = settings_to_dict(Settings(sidebar_width=410))
        self.assertEqual(settings_from_dict(saved).sidebar_width, 410)

    def test_a_silly_value_in_the_file_is_clamped(self) -> None:
        self.assertEqual(settings_from_dict({"sidebar_width": 5}).sidebar_width, 180)
        self.assertEqual(settings_from_dict({"sidebar_width": 99999}).sidebar_width, 600)
        self.assertEqual(settings_from_dict({"sidebar_width": "wide"}).sidebar_width, 280)


if __name__ == "__main__":
    unittest.main()
