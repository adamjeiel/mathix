# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for the main application window."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtWidgets import QApplication
    from mathix.ui.windows.main_window import MainWindow
    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 required for MainWindow tests")
class TestMainWindow(unittest.TestCase):
    def test_main_window_composition(self):
        """MainWindow must initialize with topbar, sidebar, editor, and math toolbar."""
        app = QApplication.instance() or QApplication(sys.argv)
        window = MainWindow()
        
        self.assertIsNotNone(window.topbar)
        self.assertIsNotNone(window.sidebar)
        self.assertIsNotNone(window.editor)
        self.assertIsNotNone(window.math_toolbar)
        
        window.deleteLater()
