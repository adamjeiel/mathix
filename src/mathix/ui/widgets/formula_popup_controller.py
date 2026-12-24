# SPDX-License-Identifier: GPL-3.0-only
"""Decides when the formula card is shown or hidden for one editor.

It also shows an image that the note links with ``![](path)``, in the same two ways.

Two ways to show it (docs/development/ui-spec.md, section 6):
- **Text cursor:** it has rested inside a ``$...$`` / ``$$...$$`` for a moment, or at once
  with Ctrl+Enter. The card appears under the cursor line.
- **Mouse pointer:** the pointer has rested over a formula. The card appears under the
  pointer.

It hides as soon as the user types or scrolls, the editor loses focus, Esc is pressed, or
(for the pointer) the mouse moves or leaves. Stopping again over a formula shows it again,
so the card also works as a live preview while writing.
"""

from __future__ import annotations

from collections.abc import Callable
from enum import Enum, auto
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QKeyEvent, QKeySequence, QMouseEvent, QShortcut, QTextCursor
from shiboken6 import isValid

from mathix.editor.markdown.images import ImageRef, find_image_at
from mathix.editor.widgets import MarkdownEditor
from mathix.math.latex.cursor import FormulaSpan, find_formula_at, index_to_utf16, utf16_to_index
from mathix.ui.widgets.formula_popup import FormulaPopup
from mathix.ui.widgets.image_popup import ImagePopup

DEFAULT_DELAY_MS = 300
HOVER_DELAY_MS = 400  # a little longer than for the cursor: the mouse passes over text a lot
_PREVIEW_SCALE = 1.25  # the formula is drawn a little larger than the text it comes from
_POINTER_HEIGHT = 14  # the card sits below the pointer, never under it
_HIT_WIDTH = 1.5  # how many characters away from a letter still counts as "over" it


class _Source(Enum):
    """What asked for the card that is on screen."""

    CURSOR = auto()
    MOUSE = auto()


class FormulaPopupController(QObject):
    """Connects an editor to a :class:`FormulaPopup`."""

    def __init__(
        self,
        editor: MarkdownEditor,
        delay_ms: int = DEFAULT_DELAY_MS,
        hover_delay_ms: int = HOVER_DELAY_MS,
    ) -> None:
        """Watch the editor's cursor and mouse to know when to show a preview."""
        super().__init__(editor)
        self._editor = editor
        self._enabled = True
        self._source: _Source | None = None
        self._pointer = QPoint()
        self._popup = FormulaPopup(editor.viewport())
        self._image_popup = ImagePopup(editor.viewport())
        self._resolve_image: Callable[[str], Path | None] = lambda _target: None

        self._timer = self._make_timer(delay_ms, self._show_for_cursor)
        self._hover_timer = self._make_timer(hover_delay_ms, self._show_for_pointer)

        editor.cursorPositionChanged.connect(self._on_cursor_moved)
        editor.textChanged.connect(self.hide)
        editor.verticalScrollBar().valueChanged.connect(self.hide)
        editor.installEventFilter(self)
        editor.viewport().setMouseTracking(True)
        editor.viewport().installEventFilter(self)

        for keys in ("Ctrl+Return", "Ctrl+Enter"):
            shortcut = QShortcut(QKeySequence(keys), editor)
            shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
            shortcut.activated.connect(self._show_for_cursor)

    @property
    def popup(self) -> FormulaPopup:
        return self._popup

    @property
    def image_popup(self) -> ImagePopup:
        return self._image_popup

    def set_image_resolver(self, resolver: Callable[[str], Path | None]) -> None:
        """How to turn the path written in a link into a file that may be shown (or None)."""
        self._resolve_image = resolver

    def set_enabled(self, enabled: bool) -> None:
        """Turn the preview on or off (a setting); turning it off also hides the card."""
        self._enabled = enabled
        if not enabled:
            self.hide()

    def hide(self) -> None:
        """Hide the card and cancel any show that was about to happen."""
        self._timer.stop()
        self._hover_timer.stop()
        self._hide_card()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Show or hide the card according to editor focus, keys and mouse movement."""
        # While the window is destroyed Qt still delivers events here, after the editor is
        # gone. There is nothing left to watch then, and touching it would raise an error.
        if not isValid(self._editor):
            return False
        kind = event.type()
        if watched is self._editor:
            if kind == QEvent.Type.FocusOut:
                self.hide()
            elif (
                kind == QEvent.Type.KeyPress
                and isinstance(event, QKeyEvent)
                and event.key() == Qt.Key.Key_Escape
            ):
                self.hide()  # still handled by the editor afterwards
        elif watched is self._editor.viewport():
            if kind == QEvent.Type.MouseMove and isinstance(event, QMouseEvent):
                self._on_pointer_moved(event.position().toPoint())
            elif kind == QEvent.Type.Leave:
                self._on_pointer_left()
        return False

    # -- text cursor ------------------------------------------------------------------

    def _on_cursor_moved(self) -> None:
        self.hide()
        if self._enabled:
            self._timer.start()

    def _show_for_cursor(self) -> None:
        if not self._enabled or not self._editor.hasFocus():
            return
        text = self._editor.toPlainText()
        index = utf16_to_index(text, self._editor.textCursor().position())
        self._show(self._target_at(text, index), self._editor.cursorRect(), _Source.CURSOR, text)

    # -- mouse pointer ----------------------------------------------------------------

    def _on_pointer_moved(self, point: QPoint) -> None:
        self._pointer = point
        if self._source is _Source.MOUSE:
            self._hide_card()  # it comes back if the pointer rests over a formula again
        if self._enabled:
            self._hover_timer.start()

    def _on_pointer_left(self) -> None:
        self._hover_timer.stop()
        if self._source is _Source.MOUSE:
            self._hide_card()

    def _show_for_pointer(self) -> None:
        if not self._enabled or not self._pointer_is_over_text():
            return
        text = self._editor.toPlainText()
        cursor = self._editor.cursorForPosition(self._pointer)
        target = self._target_at(text, utf16_to_index(text, cursor.position()))
        anchor = QRect(self._pointer.x(), self._pointer.y(), 1, _POINTER_HEIGHT)
        self._show(target, anchor, _Source.MOUSE, text)

    def _pointer_is_over_text(self) -> bool:
        """False for the empty space after the end of a line, where Qt still names a position."""
        nearest = self._editor.cursorRect(self._editor.cursorForPosition(self._pointer))
        reach = self._editor.fontMetrics().averageCharWidth() * _HIT_WIDTH
        return (
            nearest.top() <= self._pointer.y() <= nearest.bottom()
            and abs(self._pointer.x() - nearest.left()) <= reach
        )

    # -- shared -----------------------------------------------------------------------

    @staticmethod
    def _target_at(text: str, index: int) -> FormulaSpan | ImageRef | None:
        """The formula or the image link at this position, if any."""
        return find_formula_at(text, index) or find_image_at(text, index)

    def _show(
        self, span: FormulaSpan | ImageRef | None, anchor: QRect, source: _Source, text: str
    ) -> None:
        """Show the formula or image found under the cursor or the mouse."""
        if span is None:
            if self._source is source:
                self._hide_card()
            return
        if isinstance(span, ImageRef):
            self._popup.hide()
            path = self._resolve_image(span.target)
            if path is None or not self._image_popup.show_image(path, anchor):
                self._image_popup.show_missing(span.target, anchor)
            self._source = source
            return
        self._image_popup.hide()
        self._popup.show_formula(
            span.latex,
            self._below_formula(span, anchor, text),
            color=self._editor.editor_colors.text,
            font_size=self._editor.font_size * _PREVIEW_SCALE,
        )
        self._source = source

    def _below_formula(self, span: FormulaSpan | ImageRef, anchor: QRect, text: str) -> QRect:
        """Move the anchor down to the last line of the formula, so the card never covers it.

        A formula that fits on one line keeps the anchor it came with.
        """
        if "\n" not in text[span.start : span.end]:
            return anchor
        end = QTextCursor(self._editor.document())
        end.setPosition(index_to_utf16(text, span.end))
        last_line = self._editor.cursorRect(end)
        return QRect(anchor.left(), last_line.top(), anchor.width(), last_line.height())

    def _hide_card(self) -> None:
        self._popup.hide()
        self._image_popup.hide()
        self._source = None

    def _make_timer(self, interval_ms: int, slot: Callable[[], None]) -> QTimer:
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.setInterval(interval_ms)
        timer.timeout.connect(slot)
        return timer
