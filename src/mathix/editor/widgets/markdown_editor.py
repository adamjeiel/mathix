# SPDX-License-Identifier: GPL-3.0-only
"""The Markdown editor widget: autosave-friendly plain text with a notebook grid."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QMimeData, QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QContextMenuEvent,
    QFont,
    QImage,
    QKeyEvent,
    QKeySequence,
    QPainter,
    QPaintEvent,
    QResizeEvent,
    QShortcut,
    QTextBlock,
    QTextCursor,
    QTextDocument,
    QWheelEvent,
)
from PySide6.QtWidgets import QFrame, QMenu, QPlainTextEdit, QWidget

from mathix.editor.find import count_matches
from mathix.editor.markdown.emphasis import plan_emphasis
from mathix.editor.markdown.highlighting import NORMAL
from mathix.editor.markdown.tables import find_table, format_table, is_row_line
from mathix.editor.palette import GRUVBOX_DARK, EditorPalette
from mathix.editor.paper import DOCUMENT_MARGIN, MARGIN_LINE_X, rule_positions
from mathix.editor.widgets.find_bar import FindBar
from mathix.editor.widgets.highlighter import MarkdownHighlighter
from mathix.editor.widgets.line_numbers import LineNumberArea
from mathix.editor.zoom import zoomed
from mathix.i18n import tr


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
        self._attachment_saver: Callable[[bytes | Path], str | None] | None = None
        self._base_font_size = 11  # the size chosen in Settings; Ctrl+0 returns to it

        # Line number area
        self._line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self._update_line_number_area_width)
        self.updateRequest.connect(self._update_line_number_area)
        self.cursorPositionChanged.connect(self._on_cursor_position_changed)
        # Tables are tidied once the cursor leaves them (see _track_table_cursor).
        self._auto_align_tables = False  # only after the user allowed it
        self._table_anchor: QTextCursor | None = None  # start of the table the cursor is in
        self.cursorPositionChanged.connect(self._track_table_cursor)

        # Syntax highlighter
        self._colors = GRUVBOX_DARK
        self._highlighter = MarkdownHighlighter(self.document(), self._colors)

        # Room around the text: the page should not run into the window edges.
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.document().setDocumentMargin(DOCUMENT_MARGIN)

        # Tab behavior: insert 4 spaces
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))

        # Find inside the open note (Ctrl+F), floating over the top-right corner.
        self._find_bar = FindBar(self)
        self._find_bar.query_changed.connect(self._on_find_query)
        self._find_bar.next_requested.connect(lambda: self._find_step(forward=True))
        self._find_bar.previous_requested.connect(lambda: self._find_step(forward=False))
        self._find_bar.closed.connect(self.setFocus)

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
        # Ctrl+Shift+T: make the columns of the table under the cursor the same width.
        self._table_shortcut = QShortcut(QKeySequence("Ctrl+Shift+T"), self)
        self._table_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self._table_shortcut.activated.connect(self.format_table_at_cursor)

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
        self._find_bar.apply_colors(colors)

    def set_attachment_saver(self, saver: Callable[[bytes | Path], str | None] | None) -> None:
        """Let pasted or dropped images become files. ``saver`` gets PNG data or a file path
        and returns the link to write in the note, or ``None`` when it cannot be attached."""
        self._attachment_saver = saver

    def canInsertFromMimeData(self, source: QMimeData) -> bool:
        return super().canInsertFromMimeData(source) or (
            self._attachment_saver is not None and source.hasImage()
        )

    def insertFromMimeData(self, source: QMimeData) -> None:
        """Paste or drop: an image (or an image file) becomes ``![](link)``; the rest as usual."""
        links = self._attachment_links(source)
        if links:
            self.insertPlainText("\n".join(f"![]({link})" for link in links))
            return
        super().insertFromMimeData(source)

    def _attachment_links(self, source: QMimeData) -> list[str]:
        saver = self._attachment_saver
        if saver is None:
            return []
        if source.hasUrls():
            paths = [Path(url.toLocalFile()) for url in source.urls() if url.isLocalFile()]
            links = [link for path in paths if (link := saver(path)) is not None]
            if links:
                return links
        if source.hasImage() and (not source.hasText() or _is_address(source.text())):
            image = source.imageData()
            if isinstance(image, QImage) and not image.isNull():
                buffer = QBuffer()
                buffer.open(QIODevice.OpenModeFlag.WriteOnly)
                image.save(buffer, "PNG")  # type: ignore[call-overload]
                link = saver(bytes(buffer.data()))  # type: ignore[call-overload]
                return [link] if link is not None else []
        return []

    def set_heading_family(self, family: str) -> None:
        """Draw the Markdown headings in this font family (a serif for titles)."""
        self._highlighter.set_heading_family(family)

    def apply_font(self, family: str, size: int) -> None:
        """Set the editor font (``family`` empty = default) and size in points."""
        self._base_font_size = size
        self._set_font(family, size)

    def _set_font(self, family: str, size: int) -> None:
        self._font_family, self._font_size = family, size
        self._refresh_style_sheet()
        self._highlighter.set_body_font(family, float(size))
        self._update_line_number_area_width(0)
        self._line_number_area.update()

    def zoom_by(self, steps: int) -> None:
        """Make the text bigger or smaller for now (the Settings value is not changed)."""
        self._set_font(self._font_family, zoomed(self._font_size, steps))

    def reset_zoom(self) -> None:
        """Back to the font size chosen in Settings."""
        self._set_font(self._font_family, self._base_font_size)

    def wheelEvent(self, event: QWheelEvent) -> None:
        """Ctrl + wheel zooms; the plain wheel scrolls as usual."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta:
                self.zoom_by(1 if delta > 0 else -1)
            event.accept()
            return
        super().wheelEvent(event)

    # -----------------------------------------------------------------------
    # Find in the note
    # -----------------------------------------------------------------------

    def goto_line(self, line: int) -> None:
        """Put the cursor on a line (1 = the first) and select it, so it is easy to spot."""
        block = self.document().findBlockByNumber(max(line - 1, 0))
        if not block.isValid():
            return
        cursor = QTextCursor(block)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        self.setTextCursor(cursor)
        self.centerCursor()
        self.setFocus()

    def show_find(self) -> None:
        """Open the find bar, starting with the selected text if there is a single line."""
        selected = self.textCursor().selectedText()
        self._find_bar.open_bar(selected if selected and "\u2029" not in selected else "")
        self._place_find_bar()

    def _place_find_bar(self) -> None:
        self._find_bar.adjustSize()
        x = max(0, self.viewport().width() - self._find_bar.width() - 12)
        self._find_bar.move(x, 8)
        self._find_bar.raise_()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._find_bar.isVisible():
            self._place_find_bar()

    def _on_find_query(self, query: str) -> None:
        self._find_bar.set_count(count_matches(self.toPlainText(), query), searching=bool(query))
        if query:
            cursor = self.textCursor()
            cursor.setPosition(
                min(cursor.position(), cursor.anchor())
            )  # search from selection start
            self.setTextCursor(cursor)
            self._find_step(forward=True)

    def _find_step(self, *, forward: bool) -> None:
        """Select the next (or previous) match, wrapping around at the ends."""
        query = self._find_bar.query()
        if not query:
            return
        flags = QTextDocument.FindFlag(0)
        if not forward:
            flags = QTextDocument.FindFlag.FindBackward
        if not self.find(query, flags):
            wrap = QTextCursor(self.document())
            if not forward:
                wrap.movePosition(QTextCursor.MoveOperation.End)
            self.setTextCursor(wrap)
            self.find(query, flags)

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

    def is_justified(self) -> bool:
        """Return True if wrapped lines are stretched to both margins."""
        return bool(self.document().defaultTextOption().alignment() & Qt.AlignmentFlag.AlignJustify)

    def set_justified(self, enabled: bool) -> None:
        """Justify the text (both margins straight) or align it to the left.

        Qt's plain-text editor applies one alignment to the whole note: it ignores the
        alignment of single blocks, so code and tables can not be excluded. Only lines that
        wrap are stretched, and the last line of a paragraph never is, so short lines of
        code or of a table look the same either way.
        """
        option = self.document().defaultTextOption()
        option.setAlignment(
            Qt.AlignmentFlag.AlignJustify if enabled else Qt.AlignmentFlag.AlignLeft
        )
        self.document().setDefaultTextOption(option)
        self.viewport().update()

    # -----------------------------------------------------------------------
    # Tables
    # -----------------------------------------------------------------------

    def set_auto_align_tables(self, enabled: bool) -> None:
        """Turn the automatic alignment of a table (once the cursor leaves it) on or off."""
        self._auto_align_tables = enabled
        if not enabled:
            self._table_anchor = None

    def _table_around(self, block: QTextBlock) -> tuple[list[QTextBlock], int, int] | None:
        """The Markdown table that contains ``block``, or None.

        Returns ``(blocks, first, last)``: ``blocks`` is the run of lines around ``block``
        that look like table rows, and ``first`` / ``last`` are the positions in it of the
        header row and of the last row of the table. A line inside a code or formula block
        (the highlighter left a state open) is never part of a table.
        """
        blocks = [block]
        while blocks[0].previous().isValid() and is_row_line(blocks[0].previous().text()):
            blocks.insert(0, blocks[0].previous())
        while blocks[-1].next().isValid() and is_row_line(blocks[-1].next().text()):
            blocks.append(blocks[-1].next())
        lines = [each.text() for each in blocks]
        blocked = [each.userState() > NORMAL for each in blocks]
        span = find_table(lines, blocks.index(block), blocked)
        return None if span is None else (blocks, span[0], span[1])

    def _rewrite_table(self, blocks: list[QTextBlock], first: int, last: int) -> bool:
        """Replace the table lines with the tidy version, as ONE undo step.

        Only the spaces around the cells change. Returns False when it was already tidy.
        """
        old = [each.text() for each in blocks[first : last + 1]]
        new = format_table(old)
        if new == old:
            return False
        edit = QTextCursor(self.document())
        edit.setPosition(blocks[first].position())
        edit.setPosition(
            blocks[last].position() + len(blocks[last].text()), QTextCursor.MoveMode.KeepAnchor
        )
        edit.beginEditBlock()
        edit.insertText("\n".join(new))
        edit.endEditBlock()
        return True

    def format_table_at_cursor(self) -> bool:
        """Make the columns of the Markdown table under the cursor the same width (Ctrl+Shift+T).

        Returns True if the text changed (False when the cursor is not in a table, the table
        is inside a code block, the note is read-only, or the table was already tidy).
        """
        cursor = self.textCursor()
        current = cursor.block()
        found = None if self.isReadOnly() else self._table_around(current)
        if found is None:
            return False
        blocks, first, last = found
        # Read the position before editing: the old block objects are stale afterwards.
        target_number = current.blockNumber()
        column = cursor.positionInBlock()
        if not self._rewrite_table(blocks, first, last):
            return False
        target = self.document().findBlockByNumber(target_number)
        cursor.setPosition(target.position() + min(column, len(target.text())))
        self.setTextCursor(cursor)
        return True

    def _track_table_cursor(self) -> None:
        """Tidy a table once the cursor has left it (when the setting is on).

        While the cursor is in a table nothing changes, so typing is never disturbed. The
        start of that table is remembered; when the cursor is somewhere else, the table is
        aligned as a separate undo step.
        """
        if not self._auto_align_tables:
            return
        block = self.textCursor().block()
        anchor = self._table_anchor
        if anchor is None and "|" not in block.text():
            return  # the usual case while typing ordinary text: nothing to look at
        found = self._table_around(block)
        here = found[0][found[1]].blockNumber() if found is not None else None
        if anchor is not None and anchor.block().blockNumber() != here:
            # The cursor left the table it was in: tidy it once this cursor move is over.
            self._table_anchor = None
            QTimer.singleShot(0, lambda: self._align_table_left_behind(anchor))
        if found is not None:
            self._table_anchor = QTextCursor(self.document())
            self._table_anchor.setPosition(found[0][found[1]].position())

    def _align_table_left_behind(self, anchor: QTextCursor) -> None:
        """Align the table that starts where ``anchor`` is, unless the cursor came back to it."""
        block = anchor.block()
        if not self._auto_align_tables or self.isReadOnly() or not block.isValid():
            return
        found = self._table_around(block)
        if found is None:
            return
        blocks, first, last = found
        here = self.textCursor().block().blockNumber()
        if blocks[first].blockNumber() <= here <= blocks[last].blockNumber():
            return  # the user is back inside the table: leave it alone
        self._rewrite_table(blocks, first, last)

    def _context_menu(self, position: QPoint) -> QMenu:
        """The usual right-click menu, plus "Format table" when the click is on a table."""
        menu = self.createStandardContextMenu(position)
        block = self.cursorForPosition(position).block()
        found = None if self.isReadOnly() else self._table_around(block)
        if found is not None:
            menu.addSeparator()
            action = menu.addAction(tr("editor.menu_format_table"))
            action.triggered.connect(lambda: self._format_table_containing(block))
        return menu

    def _format_table_containing(self, block: QTextBlock) -> None:
        """Align the table that ``block`` belongs to, wherever the cursor is."""
        found = self._table_around(block)
        if found is not None and not self.isReadOnly():
            self._rewrite_table(*found)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        menu = self._context_menu(event.pos())
        menu.exec(event.globalPos())
        menu.deleteLater()

    def is_grid_enabled(self) -> bool:
        """Return True if math notebook grid background is active."""
        return self._grid_enabled

    def set_grid_enabled(self, enabled: bool) -> None:
        """Enable or disable math notebook grid background."""
        self._grid_enabled = enabled
        self.viewport().update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Draw the notebook paper under the text: a grid or ruled lines, and the margin line."""
        viewport = self.viewport()
        if viewport.width() > 0 and viewport.height() > 0:
            painter = QPainter(viewport)
            painter.save()
            if self._grid_enabled:
                self._paint_grid(painter, event)
            else:
                self._paint_rules(painter, event)
            painter.setPen(QColor(self._colors.margin))  # the margin line, in both modes
            margin_x = round(self.contentOffset().x()) + MARGIN_LINE_X
            painter.drawLine(margin_x, event.rect().top(), margin_x, event.rect().bottom())
            painter.restore()
            painter.end()  # must finish before the base class paints on the same viewport

        super().paintEvent(event)

    def _paint_grid(self, painter: QPainter, event: QPaintEvent) -> None:
        """Squares of 20 px, in a low-contrast color."""
        painter.setPen(QColor(self._colors.grid))
        grid_size = 20
        offset = self.contentOffset()
        left = event.rect().left()
        right = event.rect().right()
        top = event.rect().top()
        bottom = event.rect().bottom()

        start_x = left - (left % grid_size) + (offset.x() % grid_size)
        x = start_x
        while x < right:
            painter.drawLine(x, top, x, bottom)  # type: ignore[call-overload]
            x += grid_size

        start_y = top - (top % grid_size) + (offset.y() % grid_size)
        y = start_y
        while y < bottom:
            painter.drawLine(left, y, right, y)  # type: ignore[call-overload]
            y += grid_size

    def _paint_rules(self, painter: QPainter, event: QPaintEvent) -> None:
        """Ruled paper: a horizontal line under every line of text, then on below the end."""
        painter.setPen(QColor(self._colors.rule))
        offset = self.contentOffset()
        rect = event.rect()
        lines: list[tuple[float, float]] = []
        block = self.firstVisibleBlock()
        while block.isValid():
            top = self.blockBoundingGeometry(block).translated(offset).top()
            if top > rect.bottom():
                break
            layout = block.layout()
            if block.isVisible() and layout is not None:
                for index in range(layout.lineCount()):
                    line = layout.lineAt(index)
                    lines.append((top + line.y(), top + line.y() + line.height()))
            block = block.next()
        pitch = self._highlighter.body_line_height()
        for y in rule_positions(lines, pitch, rect.bottom() + 1):
            if y >= rect.top():
                painter.drawLine(rect.left(), y - 1, rect.right(), y - 1)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Handle key press events: indentation, zoom (Ctrl +, -, 0) and find (Ctrl+F)."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            key = event.key()
            if key == Qt.Key.Key_F:
                self.show_find()
                event.accept()
                return
            if key == Qt.Key.Key_0:
                self.reset_zoom()
                event.accept()
                return
            if key in (Qt.Key.Key_Plus, Qt.Key.Key_Equal, Qt.Key.Key_Minus):
                self.zoom_by(-1 if key == Qt.Key.Key_Minus else 1)
                event.accept()
                return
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


def _is_address(text: str) -> bool:
    """True if the text is only a web address or a file path (what "copy image" adds)."""
    text = text.strip()
    if not text or "\n" in text:
        return False
    return "://" in text or text.startswith(("/", "~", "file:"))
