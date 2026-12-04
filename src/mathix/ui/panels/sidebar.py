# SPDX-License-Identifier: GPL-3.0-only
"""Navigation sidebar panel for Mathix UI.

Shows the real folder tree of the active library (sub-folders and .md files)
and hides while the user types, reappearing when typing stops.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import QDir, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QFileSystemModel, QMenu, QTreeView, QVBoxLayout, QWidget

from mathix.core.models import Library


class SidebarPanel(QWidget):
    """Sidebar with the folder/.md tree of the active library.

    Signals:
        file_selected: Emitted with the absolute path of a clicked .md file.
        new_note_requested / new_folder_requested: Emitted with the folder
            where the new item should be created.
        rename_requested / delete_requested: Emitted with the item's path.

    The sidebar only ASKS (emits signals); the main window does the work.
    """

    file_selected = Signal(str)
    new_note_requested = Signal(str)
    new_folder_requested = Signal(str)
    rename_requested = Signal(str)
    delete_requested = Signal(str)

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

        # Right-click menu and keyboard shortcuts (active while the tree has focus)
        self._tree_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._tree_view.customContextMenuRequested.connect(self._show_context_menu)
        self._rename_shortcut = QShortcut(QKeySequence("F2"), self._tree_view)
        self._rename_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._rename_shortcut.activated.connect(self._rename_selected)
        self._delete_shortcut = QShortcut(QKeySequence.StandardKey.Delete, self._tree_view)
        self._delete_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._delete_shortcut.activated.connect(self._delete_selected)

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

    # -----------------------------------------------------------------------
    # Create / rename / delete requests
    # -----------------------------------------------------------------------

    def selected_path(self) -> Optional[Path]:
        """Path of the item currently selected in the tree (None if none)."""
        if self._fs_model is None:
            return None
        index = self._tree_view.currentIndex()
        if not index.isValid():
            return None
        return Path(self._fs_model.filePath(index))

    def folder_for(self, path: Optional[Path]) -> Optional[Path]:
        """Folder where a new item belongs: the item itself if it is a folder,
        its parent if it is a note, and the library root if nothing is given."""
        if self._current_library is None:
            return None
        if path is None:
            return self._current_library.root_path
        return path if path.is_dir() else path.parent

    def selected_folder(self) -> Optional[Path]:
        """Folder where a new item should go, based on the current selection."""
        return self.folder_for(self.selected_path())

    def expand_folder(self, folder: Path) -> None:
        """Open a folder in the tree so a newly created item is visible."""
        if self._fs_model is not None:
            self._tree_view.expand(self._fs_model.index(str(folder)))

    def _show_context_menu(self, position: QPoint) -> None:
        if self._fs_model is None:
            return
        index = self._tree_view.indexAt(position)
        path: Optional[Path] = None
        if index.isValid():
            self._tree_view.setCurrentIndex(index)
            path = Path(self._fs_model.filePath(index))
        folder = self.folder_for(path)
        if folder is None:
            return

        menu = QMenu(self)
        menu.addAction("New note", lambda: self.new_note_requested.emit(str(folder)))
        menu.addAction("New folder", lambda: self.new_folder_requested.emit(str(folder)))
        if path is not None:
            menu.addSeparator()
            menu.addAction("Rename (F2)", lambda: self.rename_requested.emit(str(path)))
            menu.addAction("Move to trash (Del)", lambda: self.delete_requested.emit(str(path)))
        menu.exec(self._tree_view.viewport().mapToGlobal(position))

    def _rename_selected(self) -> None:
        path = self.selected_path()
        if path is not None:
            self.rename_requested.emit(str(path))

    def _delete_selected(self) -> None:
        path = self.selected_path()
        if path is not None:
            self.delete_requested.emit(str(path))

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
