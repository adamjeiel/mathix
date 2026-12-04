# SPDX-License-Identifier: GPL-3.0-only
"""Main application window for Mathix.

Composes the topbar, sidebar, central markdown editor, and docked math toolbar
into a cohesive desktop window conforming to the Gruvbox theme and ui-spec.md.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import QFile, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QInputDialog,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from mathix.core.disk_ops import create_folder, create_note, rename_entry, trash_entry
from mathix.core.errors import NoteError
from mathix.core.models import Library
from mathix.core.repositories import JsonLibraryRepository
from mathix.core.services import LibraryService
from mathix.editor.autosave import AutosaveService
from mathix.editor.widgets import MarkdownEditor
from mathix.platform.backup import (
    DEFAULT_INTERVAL_MINUTES,
    default_backup_root,
    run_backup,
)
from mathix.platform.logging import get_logger
from mathix.platform.paths import config_dir
from mathix.ui.panels import MathToolbarPanel, SidebarPanel, TopBarPanel
from mathix.ui.widgets.compact_sidebar import CompactSidebarHost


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

        # Connect topbar buttons to actions
        self.topbar.open_library_requested.connect(self._open_library)
        self.topbar.open_note_requested.connect(self._open_note)
        self.topbar.settings_requested.connect(self._open_settings)

        # Clicking a .md file in the sidebar opens it in the editor
        self.sidebar.file_selected.connect(self._open_file)
        self._connect_file_actions()
        self._start_backup_timer()

        # Compact sidebar: the editor uses the full width and the sidebar floats over
        # its left edge when the mouse touches it (like Zen Browser's compact mode).
        self._sidebar_host = CompactSidebarHost(self.editor, self.sidebar, self)
        self.editor.textChanged.connect(self._sidebar_host.request_hide)  # typing hides it
        self._toggle_sidebar_shortcut = QShortcut(QKeySequence("Ctrl+\\"), self)
        self._toggle_sidebar_shortcut.activated.connect(self._sidebar_host.toggle_sidebar)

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
        outer_layout.addWidget(self._sidebar_host, stretch=1)

        self.setCentralWidget(outer_widget)

        # Last: bring back the library from the previous session. The sidebar shows
        # for a moment so the user knows it exists, then tucks itself away.
        self._sidebar_host.show_sidebar(animated=False)
        self._reopen_last_library()
        self._sidebar_host.request_hide(2500)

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
            self._activate_library(lib)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Error", f"Could not open library: {exc}")

    def _activate_library(self, lib: Library) -> None:
        """Make ``lib`` the library shown in the sidebar."""
        self._current_library = lib
        self.sidebar.set_library(lib)
        self.setWindowTitle(f"Mathix - {lib.name}")
        self._sidebar_host.show_sidebar()
        self._sidebar_host.request_hide(2500)

    def _reopen_last_library(self) -> None:
        """At startup, reopen the library that was active last time (if it still exists)."""
        try:
            lib = self._library_service.get_active_library()
        except Exception:  # noqa: BLE001 - a broken registry must never block startup
            return
        if lib is not None and lib.root_path.is_dir():
            self._activate_library(lib)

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
    # Create / rename / delete notes and folders
    # -----------------------------------------------------------------------

    def _connect_file_actions(self) -> None:
        """Wire create/rename/delete (sidebar menu, F2, Del) and Ctrl+N."""
        self.sidebar.new_note_requested.connect(self._new_note)
        self.sidebar.new_folder_requested.connect(self._new_folder)
        self.sidebar.rename_requested.connect(self._rename_entry)
        self.sidebar.delete_requested.connect(self._delete_entry)
        self._new_note_shortcut = QShortcut(QKeySequence.StandardKey.New, self)
        self._new_note_shortcut.activated.connect(self._new_note_from_shortcut)
        self._save_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        self._save_shortcut.activated.connect(self._save_now)

    def _start_backup_timer(self) -> None:
        """Back up the open library every few minutes (only if notes changed)."""
        self._backup_timer = QTimer(self)
        self._backup_timer.setInterval(DEFAULT_INTERVAL_MINUTES * 60 * 1000)
        self._backup_timer.timeout.connect(self._run_backup)
        self._backup_timer.start()

    def _run_backup(self) -> None:
        """Make a backup now. Failures are logged, never shown: this runs by itself."""
        if self._current_library is None:
            return
        try:
            run_backup(self._current_library.root_path, default_backup_root())
        except Exception:  # noqa: BLE001 - a failed backup must never disturb writing notes
            get_logger(__name__).exception("Automatic backup failed")

    def _save_now(self) -> None:
        """Ctrl+S: write pending changes immediately instead of waiting for autosave."""
        if self._autosave.is_dirty:
            self._autosave.save_immediately()

    def _library_root(self) -> Optional[Path]:
        """Root of the open library, or tell the user to open one."""
        if self._current_library is None:
            QMessageBox.information(self, "No Library", "Please open a library first.")
            return None
        return self._current_library.root_path

    def _ask_name(self, title: str, label: str, text: str = "") -> Optional[str]:
        """Ask the user for a name; None if they cancelled."""
        name, accepted = QInputDialog.getText(self, title, label, text=text)
        return name if accepted else None

    def _new_note_from_shortcut(self) -> None:
        """Ctrl+N: new note in the folder selected in the sidebar (or the root)."""
        root = self._library_root()
        if root is not None:
            self._new_note(str(self.sidebar.selected_folder() or root))

    def _new_note(self, folder: str) -> None:
        """Create a note in ``folder`` and open it."""
        root = self._library_root()
        title = self._ask_name("New note", "Note name:")
        if root is None or title is None:
            return
        try:
            path = create_note(Path(folder), title, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, "Error", f"Could not create the note: {exc}")
            return
        self.sidebar.expand_folder(path.parent)
        self._open_file(str(path))

    def _new_folder(self, folder: str) -> None:
        """Create a sub-folder in ``folder``."""
        root = self._library_root()
        name = self._ask_name("New folder", "Folder name:")
        if root is None or name is None:
            return
        try:
            created = create_folder(Path(folder), name, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, "Error", f"Could not create the folder: {exc}")
            return
        self.sidebar.expand_folder(created.parent)

    def _affects_open_note(self, path: Path) -> bool:
        """True if the open note is ``path`` or lives inside the folder ``path``."""
        current = self._current_note_path
        return current is not None and (current == path or path in current.parents)

    def _rename_entry(self, path_str: str) -> None:
        """Rename a note or folder, keeping the open note attached to autosave."""
        root = self._library_root()
        path = Path(path_str)
        old_name = path.stem if path.is_file() else path.name
        new_name = self._ask_name("Rename", "New name:", old_name)
        if root is None or new_name is None or new_name.strip() == old_name:
            return
        affects_open = self._affects_open_note(path)
        if affects_open and self._autosave.is_dirty:
            self._autosave.save_immediately()  # nothing pending under the old name
        try:
            new_path = rename_entry(path, new_name, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, "Error", f"Could not rename: {exc}")
            return
        if affects_open and self._current_note_path is not None:
            new_open = new_path / self._current_note_path.relative_to(path)
            self._autosave.set_target(new_open)
            self._current_note_path = new_open
            self.setWindowTitle(f"Mathix - {new_open.name}")

    @staticmethod
    def _move_to_trash(path: str) -> bool:
        """Move to the system trash with Qt. Returns True on success."""
        result = QFile.moveToTrash(path)
        # Some PySide6 versions return (ok, new_path) instead of just ok.
        return bool(result[0]) if isinstance(result, tuple) else bool(result)

    def _delete_entry(self, path_str: str) -> None:
        """Move a note or folder to the trash (asks first; never permanent)."""
        root = self._library_root()
        path = Path(path_str)
        if root is None:
            return
        kind = "folder" if path.is_dir() else "note"
        answer = QMessageBox.question(
            self,
            "Move to trash",
            f'Move the {kind} "{path.name}" to the trash?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        affects_open = self._affects_open_note(path)
        open_path = self._current_note_path
        if affects_open:
            if self._autosave.is_dirty:
                self._autosave.save_immediately()
            self._autosave.set_target(None)  # stop autosave from recreating the file
        try:
            trash_entry(path, self._move_to_trash, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, "Error", f"Could not delete: {exc}")
            if affects_open:
                self._autosave.set_target(open_path)  # nothing was deleted: re-attach
            return
        if affects_open:
            self.editor.setPlainText("")  # autosave has no target, so nothing is written
            self._current_note_path = None
            self.setWindowTitle(f"Mathix - {self._current_library.name}")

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
        self._run_backup()  # last safety copy before leaving
        super().closeEvent(event)
