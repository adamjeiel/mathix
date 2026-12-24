# SPDX-License-Identifier: GPL-3.0-only
"""Navigation sidebar panel for Mathix UI.

Shows the real folder tree of the active library (sub-folders and .md files)
and hides while the user types, reappearing when typing stops.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from PySide6.QtCore import QDir, QModelIndex, QPoint, QSize, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QKeySequence,
    QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileSystemModel,
    QLabel,
    QMenu,
    QPushButton,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from mathix.core.attachments import IMAGE_SUFFIXES, is_image_name
from mathix.core.models import Library
from mathix.i18n import tr
from mathix.ui.resources.icons import ThemedFileIcons, make_icon
from mathix.ui.themes.active import active_tokens

# A second "open" of the same note within this time is the same user action.
_REPEAT_SECONDS = 0.35


class _LibraryModel(QFileSystemModel):
    """The file tree model: folder names get the theme's folder color."""

    def data(  # type: ignore[override]
        self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole
    ) -> Any:
        if role == Qt.ItemDataRole.ForegroundRole and index.column() == 0 and self.isDir(index):
            return QBrush(QColor(active_tokens().folder))
        return super().data(index, role)


class _DropTree(QTreeView):
    """The tree, able to drag notes and folders onto other folders.

    It never moves anything itself: when something is dropped it only says WHAT was dropped
    and WHERE (``move_requested``), and the main window does the move with the safe disk
    operations. The model is left untouched, so Qt can not rename files behind our back.
    """

    move_requested = Signal(list, str)  # (paths dragged, folder they were dropped on)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)  # F2 is ours

    def _target_folder(self, position: QPoint) -> str | None:
        """Folder a drop at ``position`` goes to: the folder under it, the folder of the note
        under it, or the library root when it is dropped on the empty area."""
        model = self.model()
        if not isinstance(model, QFileSystemModel):
            return None
        index = self.indexAt(position)
        if not index.isValid():
            return model.filePath(self.rootIndex())
        path = Path(model.filePath(index))
        return str(path if model.isDir(index) else path.parent)

    @staticmethod
    def _dragged_paths(event: QDropEvent | QDragMoveEvent | QDragEnterEvent) -> list[str]:
        """The local files and folders carried by a drag."""
        return [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        # Only drags of files and folders are welcome (not text or pictures from elsewhere).
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        super().dragMoveEvent(event)  # draws the drop indicator under the pointer
        # Show the "no" cursor for a drag of anything but files.
        if not event.mimeData().hasUrls():
            event.ignore()
        else:
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        folder = self._target_folder(event.position().toPoint())
        paths = self._dragged_paths(event)
        if folder is not None and paths:
            self.move_requested.emit(paths, folder)
        # Ignored on purpose: Qt must not move or remove anything, the window does it.
        event.setDropAction(Qt.DropAction.IgnoreAction)
        event.accept()
        self.viewport().update()


class SidebarPanel(QWidget):
    """Sidebar with the folder/.md tree of the active library.

    Signals:
        file_selected: Emitted with the absolute path of a clicked .md file.
        new_note_requested / new_folder_requested: Emitted with the folder
            where the new item should be created.
        rename_requested / delete_requested: Emitted with the item's path.
        move_requested: Emitted with the dragged paths and the folder they were dropped on.
        open_library_requested / open_note_requested / settings_requested: Emitted by
            the three buttons at the bottom of the sidebar.

    The sidebar only ASKS (emits signals); the main window does the work.
    """

    file_selected = Signal(str)
    image_selected = Signal(str)  # an image of the library was clicked: view it, do not edit
    new_note_requested = Signal(str)
    new_folder_requested = Signal(str)
    rename_requested = Signal(str)
    delete_requested = Signal(str)
    move_requested = Signal(list, str)  # (paths dragged, folder they were dropped on)
    open_library_requested = Signal()
    open_note_requested = Signal()
    settings_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the library title, the file tree and the bottom buttons."""
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(2)

        # Name of the open library, so the tree always says where it comes from.
        self._icon_buttons: list[tuple[QPushButton, str]] = []  # redrawn on theme change
        self._header = QLabel(tr("sidebar.no_library"), self)
        self._header.setObjectName("sidebarHeader")
        layout.addWidget(self._header)

        self._tree_view = _DropTree(self)
        self._tree_view.setHeaderHidden(True)
        self._tree_view.setIndentation(16)
        self._tree_view.setUniformRowHeights(True)
        self._tree_view.setIconSize(QSize(16, 16))
        layout.addWidget(self._tree_view, stretch=1)
        layout.addWidget(self._build_footer())

        self._fs_model: QFileSystemModel | None = None
        self._current_library: Library | None = None
        self._last_opened: tuple[str, float] = ("", 0.0)
        self._tree_view.clicked.connect(self._on_item_clicked)
        self._tree_view.move_requested.connect(self.move_requested)  # passed on to the window
        # Enter / Return (and double click, depending on the desktop) on a note opens it too.
        self._tree_view.activated.connect(self._on_item_clicked)

        # Right-click menu and keyboard shortcuts (active while the tree has focus)
        self._tree_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._tree_view.customContextMenuRequested.connect(self._show_context_menu)
        self._rename_shortcut = QShortcut(QKeySequence("F2"), self._tree_view)
        self._rename_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._rename_shortcut.activated.connect(self._rename_selected)
        self._delete_shortcut = QShortcut(QKeySequence.StandardKey.Delete, self._tree_view)
        self._delete_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._delete_shortcut.activated.connect(self._delete_selected)

    def refresh_theme(self) -> None:
        """Redraw the icons with the colors of the theme on screen."""
        for button, icon in self._icon_buttons:
            button.setIcon(make_icon(icon))
        if self._fs_model is not None:
            self._icons = ThemedFileIcons()
            self._fs_model.setIconProvider(self._icons)
        self._tree_view.viewport().update()  # folder names are colored when drawn

    def _build_footer(self) -> QWidget:
        """The three global actions, stacked at the bottom of the sidebar."""
        footer = QWidget(self)
        footer.setObjectName("sidebarFooter")
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(footer)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(2)

        def action(icon: str, text: str, tooltip: str, signal: Any) -> QPushButton:
            button = QPushButton(text, footer)
            button.setObjectName("sidebarAction")
            button.setIcon(make_icon(icon))
            self._icon_buttons.append((button, icon))
            button.setIconSize(QSize(18, 18))
            button.setToolTip(tooltip)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFlat(True)
            button.clicked.connect(signal)
            layout.addWidget(button)
            return button

        self.btn_open_library = action(
            "library",
            tr("sidebar.open_library"),
            tr("sidebar.open_library_tip"),
            self.open_library_requested,
        )
        self.btn_open_note = action(
            "note", tr("sidebar.open_note"), tr("sidebar.open_note_tip"), self.open_note_requested
        )
        self.btn_settings = action(
            "settings", tr("sidebar.settings"), tr("sidebar.settings_tip"), self.settings_requested
        )
        return footer

    def set_library(self, library: Library) -> None:
        """Show the real folder tree of a library."""
        self._current_library = library
        self._header.setText(library.name)
        root = str(library.root_path)

        model = _LibraryModel(self)
        self._icons = ThemedFileIcons()  # kept alive: the model does not own the provider
        model.setIconProvider(self._icons)
        model.setNameFilters(["*.md", *(f"*{suffix}" for suffix in IMAGE_SUFFIXES)])
        model.setNameFilterDisables(False)  # hide other files instead of greying
        model.setReadOnly(False)  # a read-only model refuses drops; _DropTree never lets Qt move
        model.setFilter(QDir.Filter.AllDirs | QDir.Filter.Files | QDir.Filter.NoDotAndDotDot)
        model.setRootPath(root)

        self._fs_model = model
        self._tree_view.setModel(model)
        self._tree_view.setRootIndex(model.index(root))
        for column in (1, 2, 3):  # keep only the name column
            self._tree_view.hideColumn(column)

    def _on_item_clicked(self, index: QModelIndex) -> None:
        if self._fs_model is None:
            return
        path = Path(self._fs_model.filePath(index))
        if path.is_file() and not self._is_repeat(str(path)):
            if is_image_name(path.name):
                self.image_selected.emit(str(path))
            else:
                self.file_selected.emit(str(path))

    def _is_repeat(self, path: str) -> bool:
        """True if this very note was just opened (a click also counts as "activated" on
        some desktops, and must not open the note twice)."""
        now = time.monotonic()
        last_path, last_time = self._last_opened
        self._last_opened = (path, now)
        return path == last_path and now - last_time < _REPEAT_SECONDS

    # -----------------------------------------------------------------------
    # Create / rename / delete requests
    # -----------------------------------------------------------------------

    def selected_path(self) -> Path | None:
        """Path of the item currently selected in the tree (None if none)."""
        if self._fs_model is None:
            return None
        index = self._tree_view.currentIndex()
        if not index.isValid():
            return None
        return Path(self._fs_model.filePath(index))

    def folder_for(self, path: Path | None) -> Path | None:
        """Folder where a new item belongs: the item itself if it is a folder,
        its parent if it is a note, and the library root if nothing is given."""
        if self._current_library is None:
            return None
        if path is None:
            return self._current_library.root_path
        return path if path.is_dir() else path.parent

    def selected_folder(self) -> Path | None:
        """Folder where a new item should go, based on the current selection."""
        return self.folder_for(self.selected_path())

    def expand_folder(self, folder: Path) -> None:
        """Open a folder in the tree so a newly created item is visible."""
        if self._fs_model is not None:
            self._tree_view.expand(self._fs_model.index(str(folder)))

    def _show_context_menu(self, position: QPoint) -> None:
        """Offer the file actions for the item under the mouse."""
        if self._fs_model is None:
            return
        index = self._tree_view.indexAt(position)
        path: Path | None = None
        if index.isValid():
            self._tree_view.setCurrentIndex(index)
            path = Path(self._fs_model.filePath(index))
        folder = self.folder_for(path)
        if folder is None:
            return

        menu = QMenu(self)
        menu.addAction(
            tr("sidebar.menu_new_note"), lambda: self.new_note_requested.emit(str(folder))
        )
        menu.addAction(
            tr("sidebar.menu_new_folder"), lambda: self.new_folder_requested.emit(str(folder))
        )
        if path is not None:
            menu.addSeparator()
            menu.addAction(tr("sidebar.menu_rename"), lambda: self.rename_requested.emit(str(path)))
            menu.addAction(tr("sidebar.menu_trash"), lambda: self.delete_requested.emit(str(path)))
        menu.exec(self._tree_view.viewport().mapToGlobal(position))

    def _rename_selected(self) -> None:
        path = self.selected_path()
        if path is not None:
            self.rename_requested.emit(str(path))

    def _delete_selected(self) -> None:
        path = self.selected_path()
        if path is not None:
            self.delete_requested.emit(str(path))
