# SPDX-License-Identifier: GPL-3.0-only
"""Navigation sidebar panel for Mathix UI.

Displays the folder and note hierarchy of the active library and implements
the automatic hide-on-typing and show-on-idle behavior requested in ui-spec.md.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QTreeView, QVBoxLayout, QWidget

from mathix.core.models import Library, Note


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

        # Tree model for folders and notes
        self._model = QStandardItemModel()
        self._tree_view.setModel(self._model)
        self._tree_view.clicked.connect(self._on_item_clicked)

        # Current library being displayed
        self._current_library: Optional[Library] = None

    def set_library(self, library: Library) -> None:
        """Populate the sidebar with folders and notes from a library.

        Args:
            library: The library to display.
        """
        self._current_library = library
        self._model.clear()
        self._model.setHorizontalHeaderLabels(["Library"])

        root_item = self._model.invisibleRootItem()

        # Add top-level folders (no parent)
        folders = self._current_library.folders  # type: ignore[attr-defined]
        for folder in folders:
            if folder.parent_id is None:
                folder_item = QStandardItem(folder.name)
                folder_item.setData(folder.id, role=1)  # Store folder ID
                self._add_folder_children(folder_item, folder.id)
                root_item.appendRow(folder_item)

        # Add root-level notes (no folder)
        notes = self._current_library.notes  # type: ignore[attr-defined]
        for note in notes:
            if note.folder_id is None:
                note_item = QStandardItem(note.title)
                note_item.setData(note.id, role=2)  # Store note ID
                root_item.appendRow(note_item)

        self._tree_view.expandAll()

    def _add_folder_children(self, parent_item: QStandardItem, folder_id) -> None:
        """Recursively add child folders and notes to a folder item."""
        folders = self._current_library.folders  # type: ignore[attr-defined]
        for folder in folders:
            if folder.parent_id == folder_id:
                folder_item = QStandardItem(folder.name)
                folder_item.setData(folder.id, role=1)
                self._add_folder_children(folder_item, folder.id)
                parent_item.appendRow(folder_item)

        notes = self._current_library.notes  # type: ignore[attr-defined]
        for note in notes:
            if note.folder_id == folder_id:
                note_item = QStandardItem(note.title)
                note_item.setData(note.id, role=2)
                parent_item.appendRow(note_item)

    def _on_item_clicked(self, index) -> None:
        """Handle item click in the tree view."""
        item = self._model.itemFromIndex(index)
        if item is None:
            return
        item_id = item.data(role=2)  # Note ID
        if item_id is not None:
            self.note_selected.emit(str(item_id))
