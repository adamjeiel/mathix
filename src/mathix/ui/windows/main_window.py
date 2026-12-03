# SPDX-License-Identifier: GPL-3.0-only
"""Main application window for Mathix.

Composes the topbar, sidebar, central markdown editor, and docked math toolbar
into a cohesive desktop window conforming to the Gruvbox theme and ui-spec.md.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from mathix.core.models import Library
from mathix.core.repositories import (
    JsonFolderRepository,
    JsonLibraryRepository,
    JsonNoteRepository,
)
from mathix.core.services import LibraryService, NoteService
from mathix.editor.autosave import AutosaveService
from mathix.editor.widgets import MarkdownEditor
from mathix.platform.paths import config_dir
from mathix.ui.panels import MathToolbarPanel, SidebarPanel, TopBarPanel


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.setWindowTitle("Mathix")
        self.resize(1200, 800)

        # Initialize core services
        registry_path = config_dir() / "libraries.json"
        self._library_service = LibraryService(JsonLibraryRepository(registry_path=registry_path))
        self._current_library: Optional[Library] = None
        self._current_note: Optional[object] = None
        self._current_note_path: Optional[Path] = None

        # Initialize panels and editor
        self.topbar = TopBarPanel(self)
        self.sidebar = SidebarPanel(self)
        self.editor = MarkdownEditor(self)
        self.math_toolbar = MathToolbarPanel(self)

        # Connect math toolbar symbol click to editor insertion
        self.math_toolbar.symbol_clicked.connect(self.editor.insert_math_symbol)

        # Connect editor typing signals to sidebar auto-hide behavior
        self.editor.textChanged.connect(self.sidebar.notify_typing_started)

        # Timer for auto-hide sidebar (reappears after 1s of inactivity)
        self._sidebar_timer = QTimer(self)
        self._sidebar_timer.setSingleShot(True)
        self._sidebar_timer.setInterval(1000)
        self._sidebar_timer.timeout.connect(self._show_sidebar)
        self.editor.textChanged.connect(lambda: self._sidebar_timer.start())

        # Connect topbar buttons to actions
        self.topbar.open_library_requested.connect(self._open_library)
        self.topbar.open_note_requested.connect(self._open_note)
        self.topbar.settings_requested.connect(self._open_settings)

        # Connect sidebar note selection to editor
        self.sidebar.note_selected.connect(self._open_note_by_id)

        # Layout composition: Sidebar (left) + Editor (center)
        central_widget = QWidget(self)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.editor, stretch=1)

        # Set up dock widget for math toolbar (right side, docked)
        self._math_dock = QDockWidget("Math Toolbar", self)
        self._math_dock.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea)
        self._math_dock.setWidget(self.math_toolbar)
        self._math_dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetClosable
            | QDockWidget.DockWidgetFeature.DockWidgetMovable
        )
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._math_dock)

        # Add toggle action for math toolbar to topbar
        self.topbar.add_math_toolbar_action(self._math_dock.toggleViewAction())

        # Connect topbar buttons to actions
        self.topbar.open_library_requested.connect(self._open_library)
        self.topbar.open_note_requested.connect(self._open_note)
        self.topbar.settings_requested.connect(self._open_settings)

        # Connect editor typing signals to sidebar auto-hide behavior
        self.editor.textChanged.connect(self.sidebar.notify_typing_started)

        # Timer for auto-hide sidebar (reappears after 1s of inactivity)
        self._sidebar_timer = QTimer(self)
        self._sidebar_timer.setSingleShot(True)
        self._sidebar_timer.setInterval(1000)
        self._sidebar_timer.timeout.connect(self._show_sidebar)
        self.editor.textChanged.connect(lambda: self._sidebar_timer.start())

        # Main window outer layout with topbar at the top
        outer_widget = QWidget(self)
        outer_layout = QVBoxLayout(outer_widget)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)
        outer_layout.addWidget(self.topbar)
        outer_layout.addWidget(central_widget, stretch=1)

        self.setCentralWidget(outer_widget)

    # -----------------------------------------------------------------------
    # Topbar actions
    # -----------------------------------------------------------------------

    def _open_library(self) -> None:
        """Open a library folder and register it."""
        folder = QFileDialog.getExistingDirectory(self, "Choose Library Root", str(Path.home()))
        if not folder:
            return
        try:
            lib = self._library_service.open_library(Path(folder))
            self._current_library = lib
            self._init_note_service(lib.root_path)
            self.sidebar.set_library(lib)
            self.setWindowTitle(f"Mathix - {lib.name}")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Error", f"Could not open library: {exc}")

    def _init_note_service(self, library_root: Path) -> None:
        """Initialize note service for a library root."""
        folder_repo = JsonFolderRepository(library_root)
        note_repo = JsonNoteRepository(library_root)
        self._note_service = NoteService(note_repo, folder_repo)
        self._autosave = AutosaveService(debounce_ms=1000)
        self._autosave.save_failed.connect(self._on_save_failed)

    def _open_note(self) -> None:
        """Open a note file and load its content into the editor."""
        if self._current_library is None:
            QMessageBox.information(self, "No Library", "Please open a library first.")
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Note",
            str(self._current_library.root_path),
            "Markdown Files (*.md);;All Files (*)",
        )
        if not file_path:
            return
        path = Path(file_path)
        try:
            # Find note metadata by path
            note = self._note_service.get_note_by_path(
                self._current_library.id, path.relative_to(self._current_library.root_path)
            )
            if note is None:
                # Create a new note metadata entry
                note = self._note_service.create_note(
                    self._current_library.id,
                    path.stem,
                    path.relative_to(self._current_library.root_path),
                )
            # Read content from .md file
            content = self._note_service.read_note_content(note)
            self.editor.setPlainText(content)
            self._current_note = note
            self._current_note_path = path
            # Attach autosave to this file
            self._autosave.set_target(path)
            self.setWindowTitle(f"Mathix - {path.name}")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Error", f"Could not open note: {exc}")

    def _open_note_by_id(self, note_id: str) -> None:
        """Open a note by its ID (called from sidebar selection)."""
        if self._current_library is None:
            QMessageBox.information(self, "No Library", "Please open a library first.")
            return
        try:
            note = self._note_service.get_note(note_id)
            if note is None:
                QMessageBox.warning(self, "Error", f"Note {note_id} not found.")
                return
            # Read content from .md file
            content = self._note_service.read_note_content(note)
            self.editor.setPlainText(content)
            self._current_note = note
            self._current_note_path = self._current_library.root_path / note.path
            # Attach autosave to this file
            self._autosave.set_target(self._current_note_path)
            self.setWindowTitle(f"Mathix - {note.title}")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Error", f"Could not open note: {exc}")

    def _open_settings(self) -> None:
        """Open settings dialog (minimal placeholder)."""
        QMessageBox.information(
            self,
            "Settings",
            "Settings panel coming soon.\n"
            "Configure theme, backup interval, and autosave delay here.",
        )

    # -----------------------------------------------------------------------
    # Sidebar auto-hide
    # -----------------------------------------------------------------------

    def _show_sidebar(self) -> None:
        """Show the sidebar if it has been hidden."""
        if not self.sidebar.isVisible():
            self.sidebar.show()

    # -----------------------------------------------------------------------
    # Autosave integration
    # -----------------------------------------------------------------------

    def _on_save_failed(self, path: Path, error: str) -> None:
        """Show error when autosave fails."""
        QMessageBox.critical(
            self,
            "Save Failed",
            f"Could not save {path.name}:\n{error}",
        )

    def closeEvent(self, event) -> None:
        """Save pending changes before closing."""
        if self._autosave.is_dirty:
            self._autosave.save_immediately()
        super().closeEvent(event)
