# SPDX-License-Identifier: GPL-3.0-only
"""Switch the writing area between the editor and the read-only preview (Ctrl+E).

The editor stays alive and keeps its text while the preview is shown, so nothing is lost
and autosave keeps working as before. Going to the preview opens it where the editor was;
going back puts the editor's cursor where the reader was.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, QPoint, QTimer, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QStackedWidget

from mathix.editor.widgets.markdown_editor import MarkdownEditor
from mathix.math.latex.cursor import index_to_utf16
from mathix.ui.widgets.note_preview import NotePreview

_REFRESH_DELAY_MS = 150

EDITOR_PAGE = 0
PREVIEW_PAGE = 1


class PreviewMode(QObject):
    """Owns the editor/preview stack and the Ctrl+E switch between its two pages."""

    changed = Signal(bool)  # True while the preview is shown

    def __init__(
        self,
        stack: QStackedWidget,
        editor: MarkdownEditor,
        preview: NotePreview,
        note_and_root: Callable[[], tuple[Path | None, Path | None]],
        parent: QObject | None = None,
    ) -> None:
        """Put the editor and the preview in ``stack``; the editor is shown first."""
        super().__init__(parent)
        self._stack = stack
        self._editor = editor
        self._preview = preview
        self._note_and_root = note_and_root
        stack.addWidget(editor)
        stack.addWidget(preview)
        stack.setCurrentIndex(EDITOR_PAGE)
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.setInterval(_REFRESH_DELAY_MS)
        self._refresh_timer.timeout.connect(self._show_current_note)
        # Another note opened (or the file changed on disk) while reading: show it.
        editor.textChanged.connect(self._on_editor_text_changed)
        # A click on the page goes back to the editor at that spot.
        preview.edit_requested.connect(self._edit_at)

    def is_active(self) -> bool:
        """True while the preview, not the editor, is on screen."""
        return self._stack.currentIndex() == PREVIEW_PAGE

    def toggle(self) -> None:
        """Ctrl+E: from the editor to the preview, or back."""
        self.leave() if self.is_active() else self.enter()

    def enter(self) -> None:
        """Show the preview of the open note, at the place the editor was showing."""
        if self.is_active():
            return
        fraction = self._editor_fraction()
        self._show_current_note()
        self._stack.setCurrentIndex(PREVIEW_PAGE)
        self._preview.setFocus()
        # The page has no size before it is on screen; scroll once it has.
        QTimer.singleShot(0, lambda: self._preview.scroll_to_fraction(fraction))
        self.changed.emit(True)

    def leave(self, index: int | None = None) -> None:
        """Back to the editor, with its cursor where the reader was.

        ``index`` is a spot in the note's text (a click on the page); without it the editor
        goes to the place the page was showing.
        """
        if not self.is_active():
            return
        fraction = self._preview.reading_fraction()
        self._stack.setCurrentIndex(EDITOR_PAGE)
        cursor = self._editor.textCursor()
        if index is None:
            cursor.setPosition(self._position_at(fraction))
        else:
            text = self._editor.toPlainText()
            cursor.setPosition(index_to_utf16(text, min(max(index, 0), len(text))))
        self._editor.setTextCursor(cursor)
        self._editor.centerCursor()
        self._editor.setFocus()
        self.changed.emit(False)

    def _edit_at(self, index: int) -> None:
        """A click on the preview: edit there."""
        self.leave(index)

    def _editor_fraction(self) -> float:
        """How far through the note the middle of the editor's screen is (0.0 to 1.0)."""
        viewport = self._editor.viewport()
        middle = self._editor.cursorForPosition(QPoint(0, viewport.height() // 2))
        return min(max(middle.position() / max(self._length(), 1), 0.0), 1.0)

    def _position_at(self, fraction: float) -> int:
        return int(min(max(fraction, 0.0), 1.0) * self._length())

    def _length(self) -> int:
        cursor = QTextCursor(self._editor.document())
        cursor.movePosition(QTextCursor.MoveOperation.End)
        return cursor.position()

    def _show_current_note(self) -> None:
        note, root = self._note_and_root()
        self._preview.show_note(self._editor.toPlainText(), note, root)

    def _on_editor_text_changed(self) -> None:
        if self.is_active():
            self._refresh_timer.start()
