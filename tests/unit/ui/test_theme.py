# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for the Gruvbox theme application."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtWidgets import QApplication

    from mathix.ui.themes.gruvbox import apply_gruvbox_theme

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 required for theme tests")
class TestGruvboxTheme(unittest.TestCase):
    def test_theme_application(self):
        """Applying Gruvbox theme must set application font to Helvetica."""
        app = QApplication.instance() or QApplication(sys.argv)
        apply_gruvbox_theme(app)
        _ = app  # Used to initialize QApplication
        self.assertEqual(app.font().family(), "Helvetica")
