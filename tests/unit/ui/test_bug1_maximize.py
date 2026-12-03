# SPDX-License-Identifier: GPL-3.0-only
"""Reproduction test for Bug 1: App crashes/closes on resize/maximize."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtCore import QSize
    from PySide6.QtWidgets import QApplication

    from mathix.ui.windows.main_window import MainWindow

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 required")
class TestBug1MaximizeCrash(unittest.TestCase):
    def test_maximize_and_resize_does_not_crash(self):
        """Resizing and maximizing MainWindow must not crash or close the application."""
        QApplication.instance() or QApplication(sys.argv)
        window = MainWindow()
        window.show()

        # Simulate maximize and severe resize operations
        window.showMaximized()
        window.resize(QSize(1920, 1080))
        window.resize(QSize(400, 300))

        self.assertTrue(window.isVisible())
        window.deleteLater()
