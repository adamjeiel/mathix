# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for the main application Topbar panel."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtWidgets import QApplication
    from mathix.ui.panels.topbar import TopBarPanel
    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 required for Topbar tests")
class TestTopBarPanel(unittest.TestCase):
    def test_topbar_actions_exist(self):
        """TopBarPanel must expose open library, open note, and settings actions/buttons."""
        app = QApplication.instance() or QApplication(sys.argv)
        topbar = TopBarPanel()
        
        self.assertIsNotNone(topbar.btn_open_library)
        self.assertIsNotNone(topbar.btn_open_note)
        self.assertIsNotNone(topbar.btn_settings)
        
        topbar.deleteLater()
