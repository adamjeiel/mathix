# SPDX-License-Identifier: GPL-3.0-only
"""The Markdown editor widget: autosave-friendly plain text with a notebook grid."""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QKeyEvent,
    QKeySequence,
    QPainter,
    QPaintEvent,
    QShortcut,
    QTextCursor,
)
from PySide6.QtWidgets import QFrame, QPlainTextEdit, QWidget

from mathix.editor.markdown.emphasis import plan_emphasis
from mathix.editor.palette import GRUVBOX_DARK, EditorPalette
from mathix.editor.widgets.highlighter import MarkdownHighlighter
from mathix.editor.widgets.line_numbers import LineNumberArea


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
    # Emitted when cursor position changes
    cursor_position_changed = Signal(int, int)  # line, column
    # Emitted when user requests math symbol insertion
    math_symbol_requested = Signal(str)  # LaTeX text to insert

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        # Font setup
        font = QFont("Helvetica", 11)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)

        # Grid background state (Math notebook style)
        self._grid_enabled = True
        self._show_line_numbers = True
        self._font_family = ""  # "" = the application's default font
        self._font_size = 11

        # Line number area
        self._line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self._update_line_number_area_width)
        self.updateRequest.connect(self._update_line_number_area)
        self.cursorPositionChanged.connect(self._on_cursor_position_changed)

        # Syntax highlighter
        self._colors = GRUVBOX_DARK
        self._highlighter = MarkdownHighlighter(self.document(), self._colors)

        # Room around the text: the page should not run into the window edges.
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.document().setDocumentMargin(18)

        # Tab behavior: insert 4 spaces
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))

        # Initial width update
        self._update_line_number_area_width(0)

        self.apply_colors(self._colors)

        # Formatting shortcuts: Ctrl+B (bold) and Ctrl+I (italic), active while
        # the editor has focus.
        self._bold_shortcut = QShortcut(QKeySequence.StandardKey.Bold, self)
        self._bold_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self._bold_shortcut.activated.connect(self.toggle_bold)
        self._italic_shortcut = QShortcut(QKeySequence.StandardKey.Italic, self)
        self._italic_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self._italic_shortcut.activated.connect(self.toggle_italic)

    # -----------------------------------------------------------------------
    # Line number area
    # -----------------------------------------------------------------------

    @property
    def editor_colors(self) -> EditorPalette:
        """The colors currently used by the editor."""
        return self._colors

    @property
    def font_size(self) -> int:
        """The editor font size in points."""
        return self._font_size

    def apply_colors(self, colors: EditorPalette) -> None:
        """Use a color palette for background, text, grid, line numbers and highlighting."""
        self._colors = colors
        self._refresh_style_sheet()
        self._highlighter.set_palette(colors)
        self._line_number_area.update()
        self.viewport().update()

    def apply_font(self, family: str, size: int) -> None:
        """Set the editor font (``family`` empty = default) and size in points."""
        self._font_family, self._font_size = family, size
        self._refresh_style_sheet()
        self._highlighter.set_base_font_size(float(size))
        self._update_line_number_area_width(0)
        self._line_number_area.update()

    def _refresh_style_sheet(self) -> None:
        # A style sheet on the widget itself wins over the application-wide one,
        # which is also why the font is set here and not with setFont().
        colors = self._colors
        family = f" font-family: '{self._font_family}';" if self._font_family else ""
        self.setStyleSheet(
            f"QPlainTextEdit {{ background-color: {colors.background};"
            f" color: {colors.text};"
            f" selection-background-color: {colors.selection};"
            " border: none;"
            f" font-size: {self._font_size}pt;{family} }}"
        )

    def set_line_numbers_visible(self, visible: bool) -> None:
        """Show or hide the line numbers strip."""
        self._show_line_numbers = visible
        self._line_number_area.setVisible(visible)
        self._update_line_number_area_width(0)

    def line_number_area_width(self) -> int:
        """Calculate width needed for line numbers (0 when they are hidden)."""
        if not self._show_line_numbers:
            return 0
        digits = len(str(max(1, self.blockCount())))
        return 10 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_line_number_area_width(self, _: int) -> None:
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def _update_line_number_area(self, rect: QRect, dy: int) -> None:
        if dy:
            self._line_number_area.scroll(0, dy)
        else:
            self._line_number_area.update(
                0, rect.y(), self._line_number_area.width(), rect.height()
            )
        if rect.contains(self.viewport().rect()):
            self._update_line_number_area_width(0)

    def line_number_area_paint_event(self, event: QPaintEvent) -> None:
        painter = QPainter(self._line_number_area)
        colors = self._colors
        painter.fillRect(event.rect(), QColor(colors.gutter))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(QColor(colors.line_numbers))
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

    def _on_cursor_position_changed(self) -> None:
        cursor = self.textCursor()
        line = cursor.blockNumber() + 1
        column = cursor.columnNumber() + 1
        self.cursor_position_changed.emit(line, column)

    def insert_math_symbol(self, latex: str) -> None:
        """Insert LaTeX text at current cursor position.

        Args:
            latex: LaTeX text to insert (e.g., "\\alpha", "\\int_0^1").
        """
        cursor = self.textCursor()
        cursor.insertText(latex)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def selected_text(self) -> str:
        """The selected text with real line breaks (empty if nothing is selected)."""
        return self.textCursor().selectedText().replace("\u2029", "\n")

    def insert_snippet(
        self, text: str, *, cursor_back: int = 0, replace_selection: bool = False
    ) -> None:
        """Insert ``text``, put the cursor ``cursor_back`` characters before its end, and
        give the focus back to the editor (so the user can keep typing).

        A selection is replaced only when ``replace_selection`` is True (the caller
        already put it inside ``text``); otherwise the selection is kept and the text goes
        right after it.
        """
        cursor = self.textCursor()
        if cursor.hasSelection() and not replace_selection:
            cursor.setPosition(cursor.selectionEnd())
        cursor.insertText(text)
        if cursor_back > 0:
            cursor.movePosition(
                QTextCursor.MoveOperation.PreviousCharacter,
                QTextCursor.MoveMode.MoveAnchor,
                cursor_back,
            )
        self.setTextCursor(cursor)
        self.setFocus()
        self.ensureCursorVisible()

    # -----------------------------------------------------------------------
    # Bold / italic (Ctrl+B / Ctrl+I)
    # -----------------------------------------------------------------------

    def toggle_bold(self) -> None:
        """Wrap the selection in ``**`` (or remove it if already bold)."""
        self._toggle_emphasis(bold=True)

    def toggle_italic(self) -> None:
        """Wrap the selection in ``*`` (or remove it if already italic)."""
        self._toggle_emphasis(bold=False)

    def _count_stars(self, position: int, step: int) -> int:
        """Count consecutive ``*`` next to ``position`` (step -1: before, +1: after)."""
        document = self.document()
        index = position if step > 0 else position - 1
        count = 0
        while count < 3 and document.characterAt(index) == "*":
            count += 1
            index += step
        return count

    def _toggle_emphasis(self, *, bold: bool) -> None:
        cursor = self.textCursor()
        start, end = cursor.selectionStart(), cursor.selectionEnd()
        plan = plan_emphasis(self._count_stars(start, -1), self._count_stars(end, +1), bold=bold)
        keep = QTextCursor.MoveMode.KeepAnchor
        cursor.beginEditBlock()  # one undo step for the whole change
        if plan.remove:
            # Delete the closing marker first so the start position stays valid.
            cursor.setPosition(end)
            cursor.setPosition(end + plan.count, keep)
            cursor.removeSelectedText()
            cursor.setPosition(start - plan.count)
            cursor.setPosition(start, keep)
            cursor.removeSelectedText()
            new_start, new_end = start - plan.count, end - plan.count
        else:
            cursor.setPosition(end)
            cursor.insertText("*" * plan.count)
            cursor.setPosition(start)
            cursor.insertText("*" * plan.count)
            new_start, new_end = start + plan.count, end + plan.count
        cursor.endEditBlock()
        # Keep the same text selected (or the cursor between the new markers).
        cursor.setPosition(new_start)
        cursor.setPosition(new_end, keep)
        self.setTextCursor(cursor)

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

    def paintEvent(self, event: QPaintEvent) -> None:
        """Custom paint event to draw math notebook grid lines on the viewport safely."""
        if self._grid_enabled:
            viewport = self.viewport()
            if viewport.width() <= 0 or viewport.height() <= 0:
                super().paintEvent(event)
                return

            painter = QPainter(viewport)
            painter.save()

            # Gruvbox low-contrast grid line color
            grid_color = QColor(self._colors.grid)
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
            painter.end()  # must finish before the base class paints on the same viewport

        super().paintEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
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

    def _indent_selection(self, cursor: QTextCursor) -> None:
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

    def _unindent_selection(self, cursor: QTextCursor) -> None:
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
