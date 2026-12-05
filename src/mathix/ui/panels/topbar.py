# SPDX-License-Identifier: GPL-3.0-only
"""Main application topbar panel for Mathix UI.

Provides the navigation and action bar containing controls to open libraries,
open notes, and access settings, following the Gruvbox theme and Helvetica font.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget


class TopBarPanel(QWidget):
    """Topbar panel with global application controls.

    Signals:
        open_library_requested: Emitted when the user clicks 'Open Library'.
        open_note_requested: Emitted when the user clicks 'Open Note'.
        settings_requested: Emitted when the user clicks 'Settings'.
    """

    open_library_requested = Signal()
    open_note_requested = Signal()
    settings_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(10)

        # Initialize buttons requested in ui-spec.md
        self.btn_open_library = QPushButton("Open Library", self)
        self.btn_open_note = QPushButton("Open Note", self)
        self.btn_settings = QPushButton("Settings", self)

        # Connect signals
        self.btn_open_library.clicked.connect(self.open_library_requested)
        self.btn_open_note.clicked.connect(self.open_note_requested)
        self.btn_settings.clicked.connect(self.settings_requested)

        # Add to layout
        layout.addWidget(self.btn_open_library)
        layout.addWidget(self.btn_open_note)
        layout.addStretch()  # Push settings to the right
        layout.addWidget(self.btn_settings)

        self.setLayout(layout)

    def add_math_toolbar_action(self, action: QAction) -> None:
        """Add a toggle action for the math toolbar to the topbar.

        Args:
            action: A QAction (typically from QDockWidget.toggleViewAction()).
        """
        btn = QPushButton("Math Toolbar", self)
        btn.setCheckable(True)
        btn.setChecked(action.isChecked())
        btn.clicked.connect(lambda _: action.trigger())
        action.toggled.connect(btn.setChecked)
        # Insert before the stretch (settings button)
        self.layout().insertWidget(self.layout().count() - 1, btn)
