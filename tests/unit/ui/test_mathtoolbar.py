# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for the Math Toolbar panel."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtWidgets import QApplication
    from mathix.ui.panels.mathtoolbar import MathToolbarPanel
    from mathix.math.symbols import SymbolCatalog
    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 required for Math Toolbar tests")
class TestMathToolbarPanel(unittest.TestCase):
    def test_toolbar_initialization(self):
        """MathToolbarPanel must initialize with a symbol catalog and display favorite buttons."""
        app = QApplication.instance() or QApplication(sys.argv)
        catalog = SymbolCatalog()
        toolbar = MathToolbarPanel(catalog=catalog)
        
        self.assertIsNotNone(toolbar)
        self.assertGreater(len(toolbar.get_favorite_buttons()), 0)
        
        toolbar.deleteLater()
