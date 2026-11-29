# SPDX-License-Identifier: GPL-3.0-only
"""Navigation sidebar panel for Mathix UI.

Displays the folder and note hierarchy of the active library and implements
the automatic hide-on-typing and show-on-idle behavior requested in ui-spec.md.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget, QTreeView


class SidebarPanel(QWidget):
    """Sidebar panel for library file tree navigation.

    Features:
    - Tree view of folders and notes.
    - Automatic hiding when typing begins in the editor.
    - Automatic showing when typing stops (idle timeout).

    Signals:
        note_selected: Emitted when a note is selected in the tree.
    """

    note_selected = Signal(str)  # Passes note path or ID

    def __init__(self, parent: Optional[QWidget] = None, *, typing_idle_ms: int = 1000) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # File tree view widget
        self._tree_view = QTreeView(self)
        self._tree_view.setHeaderHidden(True)
        layout.addWidget(self._tree_view)

        self.setLayout(layout)

        # Idle timer to show sidebar again after typing stops
        self._show_timer = QTimer(self)
        self._show_timer.setSingleShot(True)
        self._show_timer.setInterval(typing_idle_ms)
        self._show_timer.timeout.connect(self._reveal_sidebar)

    def notify_typing_started(self) -> None:
        """Hide the sidebar immediately when typing starts."""
        self._show_timer.stop()
        if self.isVisible():
            self.hide()

    def notify_typing_stopped(self) -> None:
        """Start idle timer to show the sidebar after user pauses typing."""
        if not self.isVisible():
            self._show_timer.start()

    def _reveal_sidebar(self) -> None:
        """Show the sidebar again."""
        self.show()
