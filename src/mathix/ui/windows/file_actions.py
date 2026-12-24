# SPDX-License-Identifier: GPL-3.0-only
"""File actions of the main window: create, rename, move and trash notes and folders.

``MainWindow`` inherits from ``FileActions``. The disk work itself is done by
``core.disk_ops``; here are the questions to the user and keeping the open note attached.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QFile
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QInputDialog,
    QMainWindow,
    QMessageBox,
)

from mathix.core.attachments import (
    relink_images_after_move,
)
from mathix.core.disk_ops import (
    create_folder,
    create_note,
    move_entry,
    rename_entry,
    trash_entry,
)
from mathix.core.errors import NoteError
from mathix.core.models import Library
from mathix.editor.autosave import AutosaveService
from mathix.editor.widgets import MarkdownEditor
from mathix.i18n import tr
from mathix.platform.settings import Settings
from mathix.platform.text_file import TextFormat
from mathix.ui.panels import SidebarPanel
from mathix.ui.widgets.status_text import (
    SaveState,
)


class FileActions(QMainWindow):
    """File operations started from the sidebar or the keyboard."""

    if TYPE_CHECKING:  # provided by MainWindow
        sidebar: SidebarPanel
        editor: MarkdownEditor
        _autosave: AutosaveService
        _settings: Settings
        _current_library: Library | None
        _current_note_path: Path | None

        def _open_search(self) -> None: ...
        def _save_now(self) -> None: ...
        def _open_file(self, file_path: str) -> None: ...
        def _flush_pending(self) -> bool: ...
        def _refresh_note_status(self) -> None: ...
        def _set_save_state(self, state: SaveState | None) -> None: ...

    def _connect_file_actions(self) -> None:
        """Wire create/rename/delete (sidebar menu, F2, Del) and Ctrl+N."""
        self.sidebar.new_note_requested.connect(self._new_note)
        self.sidebar.new_folder_requested.connect(self._new_folder)
        self.sidebar.rename_requested.connect(self._rename_entry)
        self.sidebar.delete_requested.connect(self._delete_entry)
        self.sidebar.move_requested.connect(self._move_entries)
        self._new_note_shortcut = QShortcut(QKeySequence.StandardKey.New, self)
        self._new_note_shortcut.activated.connect(self._new_note_from_shortcut)
        self._find_shortcut = QShortcut(QKeySequence.StandardKey.Find, self)
        self._find_shortcut.activated.connect(self.editor.show_find)
        self._search_shortcut = QShortcut(QKeySequence("Ctrl+Shift+F"), self)
        self._search_shortcut.activated.connect(self._open_search)
        self._save_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        self._save_shortcut.activated.connect(self._save_now)

    def _library_root(self) -> Path | None:
        """Root of the open library, or tell the user to open one."""
        if self._current_library is None:
            QMessageBox.information(
                self, tr("common.no_library_title"), tr("common.no_library_text")
            )
            return None
        return self._current_library.root_path

    def _ask_name(self, title: str, label: str, text: str = "") -> str | None:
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
        title = self._ask_name(tr("main.new_note_title"), tr("main.new_note_label"))
        if root is None or title is None:
            return
        try:
            path = create_note(Path(folder), title, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_create_note", error=exc))
            return
        self.sidebar.expand_folder(path.parent)
        self._open_file(str(path))

    def _new_folder(self, folder: str) -> None:
        """Create a sub-folder in ``folder``."""
        root = self._library_root()
        name = self._ask_name(tr("main.new_folder_title"), tr("main.new_folder_label"))
        if root is None or name is None:
            return
        try:
            created = create_folder(Path(folder), name, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_create_folder", error=exc))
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
        new_name = self._ask_name(tr("main.rename_title"), tr("main.rename_label"), old_name)
        if root is None or new_name is None or new_name.strip() == old_name:
            return
        affects_open = self._affects_open_note(path)
        if affects_open and not self._flush_pending():
            return  # the text is not on disk yet: renaming now could lose it
        try:
            new_path = rename_entry(path, new_name, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_rename", error=exc))
            return
        if affects_open and self._current_note_path is not None:
            new_open = new_path / self._current_note_path.relative_to(path)
            self._autosave.set_target(new_open, self._autosave.text_format)
            self._current_note_path = new_open
            self._refresh_note_status()
            self.setWindowTitle(f"Mathix - {new_open.name}")

    def _move_entries(self, paths: list[str], folder: str) -> None:
        """Drag and drop in the sidebar: move notes and folders into ``folder``.

        Each item is moved with the safe disk operation (never overwrites, stays inside the
        library). The open note is kept attached to autosave, and the image links of moved
        notes are adjusted so their pictures still show. A problem with one item is
        reported and the others still move.
        """
        root = self._library_root()
        if root is None:
            return
        destination = Path(folder)
        moving = [Path(text) for text in paths]
        # An item whose parent folder is also being moved comes along with it already.
        moving = [path for path in moving if not any(other in path.parents for other in moving)]
        for path in moving:
            self._move_one(path, destination, root)
        self.sidebar.expand_folder(destination)

    def _move_one(self, path: Path, destination: Path, root: Path) -> None:
        """Move one item (see ``_move_entries``); shows a message when it can not."""
        affects_open = self._affects_open_note(path)
        if affects_open and not self._flush_pending():
            return  # the text is not on disk yet: moving now could lose it
        open_path = self._current_note_path
        text_format = self._autosave.text_format  # read before detaching, which resets it
        if affects_open:
            self._autosave.set_target(None)  # no write may land on the old place meanwhile
        relinked = 0
        try:
            new_path = move_entry(path, destination, library_root=root)
            if new_path != path:
                if self._settings.relink_images_on_move:  # only with the user's permission
                    relinked = relink_images_after_move(path, new_path, root)
                elif relink_images_after_move(path, new_path, root, dry_run=True):
                    self.statusBar().showMessage(tr("main.move_links_kept"), 10_000)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_move", error=exc))
            if affects_open and open_path is not None and open_path.exists():
                self._autosave.set_target(open_path, text_format)  # nothing moved: re-attach
            elif affects_open and open_path is not None:
                # The move happened but the links could not be adjusted: follow the note.
                self._follow_moved_note(path, destination / path.name, open_path, text_format)
            return
        if affects_open and open_path is not None:
            self._follow_moved_note(path, new_path, open_path, text_format, reload=relinked > 0)

    def _follow_moved_note(
        self,
        old_item: Path,
        new_item: Path,
        open_path: Path,
        text_format: TextFormat,
        *,
        reload: bool = False,
    ) -> None:
        """Keep the open note attached to autosave after it (or its folder) moved.

        With ``reload`` the note is read again from disk, because its image links were just
        rewritten there and the editor must not save its old text over them.
        """
        new_open = new_item / open_path.relative_to(old_item) if old_item.is_dir() else new_item
        if reload:
            self._open_file(str(new_open))
            return
        self._autosave.set_target(new_open, text_format)
        self._current_note_path = new_open
        self._refresh_note_status()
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
        question = "main.trash_question_folder" if path.is_dir() else "main.trash_question_note"
        answer = QMessageBox.question(
            self,
            tr("main.trash_title"),
            tr(question, name=path.name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        affects_open = self._affects_open_note(path)
        open_path = self._current_note_path
        text_format = self._autosave.text_format  # read before detaching, which resets it
        if affects_open:
            if not self._flush_pending():
                return  # keep the note and its unsaved text instead of trashing it
            self._autosave.set_target(None)  # stop autosave from recreating the file
        try:
            trash_entry(path, self._move_to_trash, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_delete", error=exc))
            if affects_open:
                self._autosave.set_target(open_path, text_format)  # nothing was deleted: re-attach
            return
        if affects_open:
            self.editor.setPlainText("")  # autosave has no target, so nothing is written
            self._current_note_path = None
            self._refresh_note_status()
            self._set_save_state(None)
            name = self._current_library.name if self._current_library else "Mathix"
            self.setWindowTitle(f"Mathix - {name}")
