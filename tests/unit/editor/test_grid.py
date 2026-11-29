# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for the math notebook grid background feature in the editor."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtWidgets import QApplication
    from mathix.editor.widgets import MarkdownEditor
    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 required for editor grid tests")
class TestMarkdownEditorGrid(unittest.TestCase):
    def test_grid_background_enabled_by_default(self):
        """MarkdownEditor must have math notebook grid background enabled by default."""
        app = QApplication.instance() or QApplication(sys.argv)
        editor = MarkdownEditor()
        self.assertTrue(editor.is_grid_enabled())
        editor.deleteLater()
