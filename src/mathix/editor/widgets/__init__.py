# SPDX-License-Identifier: GPL-3.0-only
"""Native Qt editor widget for Mathix.

This module provides a QPlainTextEdit-based editor with Markdown syntax
highlighting, line numbers, and integration points for autosave and math
toolbar insertion. It uses only Qt Widgets (no WebEngine).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

try:
    from PySide6.QtCore import QRect, Qt, Signal, Slot
    from PySide6.QtGui import (
        QColor,
        QFont,
        QPainter,
        QSyntaxHighlighter,
        QTextCharFormat,
        QTextCursor,
        QTextDocument,
    )
    from PySide6.QtWidgets import QPlainTextEdit, QWidget
    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False
    # Dummy fallbacks for type checking in non-GUI environments
    QPlainTextEdit = object  # type: ignore
    QWidget = object  # type: ignore
    QSyntaxHighlighter = object  # type: ignore


# ---------------------------------------------------------------------------
# Syntax Highlighter
# ---------------------------------------------------------------------------


class MarkdownHighlighter(QSyntaxHighlighter):
    """Syntax highlighter for Markdown text.

    Highlights:
    - Headings (# ...)
    - Bold (**text** / __text__)
    - Internal links [[Note Name]]
    - External links [text](url)
    - Inline math $...$
    - Block math $$...$$
    - List items (-, *, +, 1.)
    - Code blocks (```)
    """

    def __init__(self, document: QTextDocument) -> None:
        super().__init__(document)
        self._rules = self._build_rules()

    def _build_rules(self) -> list[tuple]:
        """Build highlighting rules as (pattern, format) tuples."""
        rules = []

        # Headings
        heading_format = QTextCharFormat()
        heading_format.setFontWeight(QFont.Weight.Bold)
        heading_format.setForeground(QColor("#2196F3"))  # Blue
        for level in range(1, 7):
            pattern = rf"^(#{{{level}}})\s+.*$"
            rules.append((pattern, heading_format))

        # Bold **text** or __text__
        bold_format = QTextCharFormat()
        bold_format.setFontWeight(QFont.Weight.Bold)
        bold_format.setForeground(QColor("#E91E63"))  # Pink
        rules.append((r"\*\*.+?\*\*", bold_format))
        rules.append((r"__.+?__", bold_format))

        # Internal links [[Note Name]]
        link_format = QTextCharFormat()
        link_format.setForeground(QColor("#009688"))  # Teal
        link_format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)
        rules.append((r"\[\[[^\]]+\]\]", link_format))

        # External links [text](url)
        ext_link_format = QTextCharFormat()
        ext_link_format.setForeground(QColor("#3F51B5"))  # Indigo
        ext_link_format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)
        rules.append((r"\[[^\]]+\]\([^)]+\)", ext_link_format))

        # Inline math $...$
        math_format = QTextCharFormat()
        math_format.setForeground(QColor("#FF9800"))  # Orange
        math_format.setFontItalic(True)
        rules.append((r"(?<!\$)\$(?!\$).+?(?<!\$)\$(?!\$)", math_format))

        # Block math $$...$$
        block_math_format = QTextCharFormat()
        block_math_format.setForeground(QColor("#FF9800"))
        block_math_format.setFontItalic(True)
        block_math_format.setBackground(QColor("#FFF3E0"))  # Light orange bg
        rules.append((r"\$\$.+?\$\$", block_math_format))

        # List items
        list_format = QTextCharFormat()
        list_format.setForeground(QColor("#757575"))  # Grey
        rules.append((r"^[\s]*[-*+]\s+.*$", list_format))
        rules.append((r"^[\s]*\d+\.\s+.*$", list_format))

        # Code blocks ```
        code_format = QTextCharFormat()
        code_format.setFontFamily("Monospace")
        code_format.setForeground(QColor("#4CAF50"))  # Green
        code_format.setBackground(QColor("#F5F5F5"))
        rules.append((r"^```.*$", code_format))

        return [(re.compile(p, re.MULTILINE | re.DOTALL), fmt) for p, fmt in rules]

    def highlightBlock(self, text: str) -> None:
        """Apply highlighting to a single block (line)."""
        for pattern, fmt in self._rules:
            for match in pattern.finditer(text):
                start, end = match.span()
                self.setFormat(start, end - start, fmt)


# ---------------------------------------------------------------------------
# Line Number Area
# ---------------------------------------------------------------------------


class LineNumberArea(QWidget):
    """Widget displaying line numbers to the left of the editor."""

    def __init__(self, editor: "MarkdownEditor") -> None:
        super().__init__(editor)
        self._editor = editor

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(self._editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self._editor.line_number_area_paint_event(event)


# ---------------------------------------------------------------------------
# Main Editor Widget
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class EditorState:
    """Serializable editor state for persistence."""

    content: str
    cursor_position: int
    scroll_position: int


class MarkdownEditor(QPlainTextEdit):
    """Main Markdown editor widget.

    Features:
    - Line numbers
    - Markdown syntax highlighting
    - Tab handling (insert spaces)
    - Content change signal with debounce support
    - Math symbol insertion at cursor
    - State serialization for persistence
    """

    # Emitted when content changes (after debounce in autosave service)
    content_changed = Signal(str)
    # Emitted when cursor position changes
    cursor_position_changed = Signal(int, int)  # line, column
    # Emitted when user requests math symbol insertion
    math_symbol_requested = Signal(str)  # LaTeX text to insert

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        # Font setup
        font = QFont("Helvetica", 11)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)

        # Grid background state (Math notebook style)
        self._grid_enabled = True

        # Line number area
        self._line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self._update_line_number_area_width)
        self.updateRequest.connect(self._update_line_number_area)
        self.cursorPositionChanged.connect(self._on_cursor_position_changed)
        self.textChanged.connect(self._on_text_changed)

        # Syntax highlighter
        self._highlighter = MarkdownHighlighter(self.document())

        # Tab behavior: insert 4 spaces
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))

        # Initial width update
        self._update_line_number_area_width(0)

    # -----------------------------------------------------------------------
    # Line number area
    # -----------------------------------------------------------------------

    def line_number_area_width(self) -> int:
        """Calculate width needed for line numbers."""
        digits = len(str(max(1, self.blockCount())))
        space = 10 + self.fontMetrics().horizontalAdvance("9") * digits
        return space

    def _update_line_number_area_width(self, _):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def _update_line_number_area(self, rect: QRect, dy: int):
        if dy:
            self._line_number_area.scroll(0, dy)
        else:
            self._line_number_area.update(0, rect.y(), self._line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_line_number_area_width(0)

    def line_number_area_paint_event(self, event):
        painter = QPainter(self._line_number_area)
        painter.fillRect(event.rect(), QColor("#3c3836"))  # Gruvbox dark background

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(QColor("#ebdbb2"))  # Gruvbox foreground
                painter.drawText(
                    0,
                    int(top),
                    self._line_number_area.width() - 5,
                    self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight,
                    number,
                )
            block = block.next()
            block_number += 1
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()

    # -----------------------------------------------------------------------
    # Cursor & content handling
    # -----------------------------------------------------------------------

    def _on_cursor_position_changed(self):
        cursor = self.textCursor()
        line = cursor.blockNumber() + 1
        column = cursor.columnNumber() + 1
        self.cursor_position_changed.emit(line, column)

    def _on_text_changed(self):
        # Emit content change signal (autosave service will debounce)
        self.content_changed.emit(self.toPlainText())

    def insert_math_symbol(self, latex: str) -> None:
        """Insert LaTeX text at current cursor position.

        Args:
            latex: LaTeX text to insert (e.g., "\\alpha", "\\int_0^1").
        """
        cursor = self.textCursor()
        cursor.insertText(latex)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def get_state(self) -> EditorState:
        """Return current editor state for persistence."""
        cursor = self.textCursor()
        return EditorState(
            content=self.toPlainText(),
            cursor_position=cursor.position(),
            scroll_position=self.verticalScrollBar().value(),
        )

    def restore_state(self, state: EditorState) -> None:
        """Restore editor state from persistence."""
        self.setPlainText(state.content)
        cursor = self.textCursor()
        cursor.setPosition(min(state.cursor_position, len(state.content)))
        self.setTextCursor(cursor)
        self.verticalScrollBar().setValue(state.scroll_position)

    # -----------------------------------------------------------------------
    # Key handling
    # -----------------------------------------------------------------------

    def is_grid_enabled(self) -> bool:
        """Return True if math notebook grid background is active."""
        return self._grid_enabled

    def set_grid_enabled(self, enabled: bool) -> None:
        """Enable or disable math notebook grid background."""
        self._grid_enabled = enabled
        self.viewport().update()

    def paintEvent(self, event):
        """Custom paint event to draw math notebook grid lines on the viewport safely."""
        if self._grid_enabled:
            viewport = self.viewport()
            if viewport.width() <= 0 or viewport.height() <= 0:
                super().paintEvent(event)
                return

            painter = QPainter(viewport)
            painter.save()

            # Gruvbox low-contrast grid line color
            grid_color = QColor("#32302f")
            painter.setPen(grid_color)

            grid_size = 20  # 20px grid spacing

            offset = self.contentOffset()
            left = event.rect().left()
            right = event.rect().right()
            top = event.rect().top()
            bottom = event.rect().bottom()

            # Draw vertical lines
            start_x = left - (left % grid_size) + (offset.x() % grid_size)
            x = start_x
            while x < right:
                painter.drawLine(x, top, x, bottom)
                x += grid_size

            # Draw horizontal lines
            start_y = top - (top % grid_size) + (offset.y() % grid_size)
            y = start_y
            while y < bottom:
                painter.drawLine(left, y, right, y)
                y += grid_size

            painter.restore()

        super().paintEvent(event)

    def keyPressEvent(self, event):
        """Handle key press events for indentation and unindentation."""
        # Handle Tab key for indentation
        if event.key() == Qt.Key.Key_Tab and not event.modifiers():
            cursor = self.textCursor()
            if cursor.hasSelection():
                # Indent selected lines
                self._indent_selection(cursor)
            else:
                # Insert 4 spaces
                cursor.insertText("    ")
            event.accept()
            return
        # Handle Shift+Tab for unindent
        if event.key() == Qt.Key.Key_Backtab:  # Shift+Tab
            cursor = self.textCursor()
            if cursor.hasSelection():
                self._unindent_selection(cursor)
            event.accept()
            return
        super().keyPressEvent(event)

    def _indent_selection(self, cursor: QTextCursor):
        """Indent all lines in the selection."""
        cursor.beginEditBlock()
        start_line = cursor.selectionStart()
        end_line = cursor.selectionEnd()
        cursor.setPosition(start_line)
        cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
        start_block = cursor.blockNumber()
        cursor.setPosition(end_line)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
        end_block = cursor.blockNumber()

        for block_num in range(start_block, end_block + 1):
            block = self.document().findBlockByNumber(block_num)
            block_cursor = QTextCursor(block)
            block_cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
            block_cursor.insertText("    ")
        cursor.endEditBlock()

    def _unindent_selection(self, cursor: QTextCursor):
        """Remove one level of indentation from selected lines."""
        cursor.beginEditBlock()
        start_line = cursor.selectionStart()
        end_line = cursor.selectionEnd()
        cursor.setPosition(start_line)
        cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
        start_block = cursor.blockNumber()
        cursor.setPosition(end_line)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
        end_block = cursor.blockNumber()

        for block_num in range(start_block, end_block + 1):
            block = self.document().findBlockByNumber(block_num)
            text = block.text()
            if text.startswith("    "):
                block_cursor = QTextCursor(block)
                block_cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
                block_cursor.movePosition(
                    QTextCursor.MoveOperation.NextCharacter,
                    QTextCursor.MoveMode.KeepAnchor,
                    4,
                )
                block_cursor.removeSelectedText()
        cursor.endEditBlock()


# ---------------------------------------------------------------------------
# Import re at module level for highlighter
# ---------------------------------------------------------------------------

import re