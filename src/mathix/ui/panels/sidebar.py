# SPDX-License-Identifier: GPL-3.0-only
"""Navigation sidebar panel for Mathix UI.

Shows the real folder tree of the active library (sub-folders and .md files)
and hides while the user types, reappearing when typing stops.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import QDir, QTimer, Signal
from PySide6.QtWidgets import QFileSystemModel, QTreeView, QVBoxLayout, QWidget

from mathix.core.models import Library


class SidebarPanel(QWidget):
    """Sidebar with the folder/.md tree of the active library.

    Signals:
        file_selected: Emitted with the absolute path of a clicked .md file.
    """

    file_selected = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None, *, typing_idle_ms: int = 1000) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        self._tree_view = QTreeView(self)
        self._tree_view.setHeaderHidden(True)
        layout.addWidget(self._tree_view)

        self._show_timer = QTimer(self)
        self._show_timer.setSingleShot(True)
        self._show_timer.setInterval(typing_idle_ms)
        self._show_timer.timeout.connect(self._reveal_sidebar)

        self._fs_model: Optional[QFileSystemModel] = None
        self._current_library: Optional[Library] = None
        self._tree_view.clicked.connect(self._on_item_clicked)

    def set_library(self, library: Library) -> None:
        """Show the real folder tree of a library."""
        self._current_library = library
        root = str(library.root_path)

        model = QFileSystemModel(self)
        model.setNameFilters(["*.md"])
        model.setNameFilterDisables(False)  # hide other files instead of greying
        model.setFilter(QDir.Filter.AllDirs | QDir.Filter.Files | QDir.Filter.NoDotAndDotDot)
        model.setRootPath(root)

        self._fs_model = model
        self._tree_view.setModel(model)
        self._tree_view.setRootIndex(model.index(root))
        for column in (1, 2, 3):  # keep only the name column
            self._tree_view.hideColumn(column)

    def _on_item_clicked(self, index) -> None:
        if self._fs_model is None:
            return
        path = Path(self._fs_model.filePath(index))
        if path.is_file():
            self.file_selected.emit(str(path))

    def notify_typing_started(self) -> None:
        """Hide the sidebar immediately when typing starts."""
        self._show_timer.stop()
        if self.isVisible():
            self.hide()

    def notify_typing_stopped(self) -> None:
        """Start idle timer to show the sidebar after the user pauses typing."""
        if not self.isVisible():
            self._show_timer.start()

    def _reveal_sidebar(self) -> None:
        """Show the sidebar again."""
        self.show()
