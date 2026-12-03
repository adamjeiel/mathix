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
        self._current_note_path: Optional[Path] = None
        self._note_service: Optional[NoteService] = None

        # Initialize panels and editor
        self.topbar = TopBarPanel(self)
        self.sidebar = SidebarPanel(self)
        self.editor = MarkdownEditor(self)
        self.math_toolbar = MathToolbarPanel(self)

        # Autosave: created once; every edit in the editor is fed to it.
        self._autosave = AutosaveService(debounce_ms=1000)
        self._autosave.save_failed.connect(self._on_save_failed)
        self.editor.textChanged.connect(self._on_editor_changed)

        # Connect math toolbar symbol click to editor insertion
        self.math_toolbar.symbol_clicked.connect(self.editor.insert_math_symbol)

        # Sidebar auto-hide: hides on typing, reappears after 1s of inactivity
        self.editor.textChanged.connect(self.sidebar.notify_typing_started)
        self._sidebar_timer = QTimer(self)
        self._sidebar_timer.setSingleShot(True)
        self._sidebar_timer.setInterval(1000)
        self._sidebar_timer.timeout.connect(self._show_sidebar)
        self.editor.textChanged.connect(lambda: self._sidebar_timer.start())

        # Connect topbar buttons to actions
        self.topbar.open_library_requested.connect(self._open_library)
        self.topbar.open_note_requested.connect(self._open_note)
        self.topbar.settings_requested.connect(self._open_settings)

        # Clicking a .md file in the sidebar opens it in the editor
        self.sidebar.file_selected.connect(self._open_file)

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

    def _open_note(self) -> None:
        """Choose a .md file and open it in the editor."""
        if self._current_library is None:
            QMessageBox.information(self, "No Library", "Please open a library first.")
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Note",
            str(self._current_library.root_path),
            "Markdown Files (*.md);;All Files (*)",
        )
        if file_path:
            self._open_file(file_path)

    def _open_file(self, file_path: str) -> None:
        """Load a .md file into the editor and attach autosave to it."""
        path = Path(file_path)
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            QMessageBox.warning(self, "Error", f"Could not open note: {exc}")
            return
        # Order matters: flush the previous file, load the text with no target
        # attached (so it is not written anywhere), then attach the new file.
        self._autosave.set_target(None)
        self.editor.setPlainText(content)
        self._autosave.set_target(path)
        self._current_note_path = path
        self.setWindowTitle(f"Mathix - {path.name}")

    def _on_editor_changed(self) -> None:
        """Feed every edit to the autosave service."""
        self._autosave.on_content_changed(self.editor.toPlainText())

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