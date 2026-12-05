# SPDX-License-Identifier: GPL-3.0-only
"""Main application topbar panel for Mathix UI.

Provides the navigation and action bar containing controls to open libraries,
open notes, and access settings. Buttons carry an icon (and a text for the main
actions) and are styled by the application style sheet via the ``#topbar`` name.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QHBoxLayout, QLabel, QToolButton, QWidget

from mathix.ui.resources.icons import make_icon

_ICON_SIZE = QSize(18, 18)


def _tool_button(parent: QWidget, icon_name: str, tooltip: str, text: str = "") -> QToolButton:
    """A flat button with an icon, and a text beside it when ``text`` is given."""
    button = QToolButton(parent)
    button.setIcon(make_icon(icon_name))
    button.setIconSize(_ICON_SIZE)
    button.setToolTip(tooltip)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    if text:
        button.setText(text)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    else:
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
    return button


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
        # Without this a plain QWidget ignores the background of its style sheet rule.
        self.setObjectName("topbar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 14, 8)
        layout.setSpacing(4)

        wordmark = QLabel("Mathix", self)
        wordmark.setObjectName("wordmark")

        self.btn_open_library = _tool_button(
            self, "library", "Choose the folder that holds your notes", "Open Library"
        )
        self.btn_open_note = _tool_button(self, "note", "Open a note file", "Open Note")
        self.btn_settings = _tool_button(self, "settings", "Settings")

        self.btn_open_library.clicked.connect(self.open_library_requested)
        self.btn_open_note.clicked.connect(self.open_note_requested)
        self.btn_settings.clicked.connect(self.settings_requested)

        layout.addWidget(wordmark)
        layout.addSpacing(10)
        layout.addWidget(self.btn_open_library)
        layout.addWidget(self.btn_open_note)
        layout.addStretch()  # pushes what follows to the right edge
        layout.addWidget(self.btn_settings)

    def add_math_toolbar_action(self, action: QAction) -> None:
        """Add a toggle button for the math symbols panel, next to Settings.

        Args:
            action: A QAction (typically from QDockWidget.toggleViewAction()).
        """
        button = _tool_button(self, "symbols", "Show or hide the math symbols")
        button.setCheckable(True)
        button.setChecked(action.isChecked())
        button.clicked.connect(lambda _: action.trigger())
        action.toggled.connect(button.setChecked)
        layout = self.layout()
        if layout is not None:
            layout.insertWidget(layout.count() - 1, button)  # just before Settings
