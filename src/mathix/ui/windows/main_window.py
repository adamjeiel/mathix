# SPDX-License-Identifier: GPL-3.0-only
"""Main application window for Mathix UI.

Composes the topbar, sidebar, central markdown editor, and docked math toolbar
into a cohesive desktop window conforming to the Gruvbox theme and ui-spec.md.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QDockWidget

from mathix.editor.widgets import MarkdownEditor
from mathix.ui.panels import TopBarPanel, SidebarPanel, MathToolbarPanel


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.setWindowTitle("Mathix")
        self.resize(1200, 800)

        # Central widget container
        central_widget = QWidget(self)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Initialize panels and editor
        self.topbar = TopBarPanel(self)
        self.sidebar = SidebarPanel(self)
        self.editor = MarkdownEditor(self)
        self.math_toolbar = MathToolbarPanel(self)

        # Connect math toolbar symbol click to editor insertion
        self.math_toolbar.symbol_clicked.connect(self.editor.insert_math_symbol)

        # Connect editor typing signals to sidebar auto-hide behavior
        self.editor.textChanged.connect(self.sidebar.notify_typing_started)
        # Note: A timer or idle check can trigger notify_typing_stopped, or we wire it simply

        # Layout composition: Sidebar (left) + Editor (center)
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.editor, stretch=1)

        # Set up dock widget for math toolbar (right side, docked)
        self._math_dock = QDockWidget("Math Toolbar", self)
        self._math_dock.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea)
        self._math_dock.setWidget(self.math_toolbar)
        self._math_dock.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetClosable)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._math_dock)

        # Main window outer layout with topbar at the top
        outer_widget = QWidget(self)
        outer_layout = QVBoxLayout(outer_widget)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)
        outer_layout.addWidget(self.topbar)
        outer_layout.addWidget(central_widget, stretch=1)

        self.setCentralWidget(outer_widget)
