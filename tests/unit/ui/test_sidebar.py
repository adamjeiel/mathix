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
        app = QApplication.instance() or QApplication(sys.argv)
        sidebar = SidebarPanel()
        sidebar.show()
        
        self.assertTrue(sidebar.isVisible())
        
        sidebar.deleteLater()
