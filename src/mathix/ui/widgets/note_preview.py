# SPDX-License-Identifier: GPL-3.0-only
"""The read-only preview of a note: text, formulas and images, drawn and never editable.

It shows the same text the editor holds (a copy: the note on disk and the editor are never
changed by it). Qt's Markdown renderer lays out headings, lists, tables and code; the
formulas and images are pictures put in through ``preview_content``. Resizing the window
redraws the pictures to fit the new width, keeping the reader at the same place.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QImageReader,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPalette,
    QResizeEvent,
    QShowEvent,
    QTextBlock,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFormat,
    QTextImageFormat,
    QTextTable,
)
from PySide6.QtWidgets import QTextBrowser, QWidget

from mathix.editor.palette import EditorPalette
from mathix.editor.paper import MARGIN_LINE_X, uniform_rules
from mathix.editor.widgets.highlighter import layout_line_height
from mathix.math.rendering import RenderedFormula
from mathix.math.rendering import render as render_formula
from mathix.ui.widgets.preview_code import style_code
from mathix.ui.widgets.preview_content import (
    FORMULA_PREFIX,
    PreviewContent,
    build_preview,
    locate_in_source,
)
from mathix.ui.widgets.preview_rows import fit_to_rows

DOCUMENT_MARGIN = 28  # blank space around the text, in pixels
INLINE_FORMULA_SCALE = 1.1  # math is drawn a little larger than the text beside it
BLOCK_FORMULA_SCALE = 1.4
INLINE_MAX_EM = 4.0  # an inline formula taller than this many text heights stays as typed
_RESIZE_DELAY_MS = 150
_MAX_IMAGE_PIXELS = 120_000_000  # same limit as the full-size image viewer


class NotePreview(QTextBrowser):
    """A read-only page showing one note, with its formulas and images drawn."""

    edit_requested = Signal(int)  # a click: the index in the note's text to edit at

    def __init__(self, parent: QWidget | None = None) -> None:
        """Start empty, read-only, with links switched off."""
        super().__init__(parent)
        self.setObjectName("notePreview")
        self.setReadOnly(True)
        self.setOpenLinks(False)
        self.setOpenExternalLinks(False)
        self.setFrameShape(QTextBrowser.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.document().setDocumentMargin(DOCUMENT_MARGIN)
        self._text = ""
        self._note: Path | None = None
        self._root: Path | None = None
        self._colors: EditorPalette | None = None
        self._font_family = ""
        self._font_size = 12
        self._heading_family = "serif"
        self._justified = False
        self._grid = True
        self._built_width = 0
        self._built_viewport = 0
        self._content: PreviewContent | None = None
        self._press_at: QPoint | None = None
        self.click_to_edit = True  # a click asks to go back to the editor (Settings)
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(_RESIZE_DELAY_MS)
        self._resize_timer.timeout.connect(self._redraw_for_new_width)

    # --- What the preview shows ---------------------------------------------------------

    def show_note(self, text: str, note: Path | None, root: Path | None) -> None:
        """Draw ``text`` (a note's content, as typed) from the top."""
        self._text, self._note, self._root = text, note, root
        self._rebuild()
        self.verticalScrollBar().setValue(0)

    def apply_colors(self, colors: EditorPalette) -> None:
        """Use the editor's colors, so the preview looks like the same page."""
        self._colors = colors
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Base, QColor(colors.background))
        palette.setColor(QPalette.ColorRole.Text, QColor(colors.text))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(colors.selection))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(colors.text))
        self.setPalette(palette)
        self.viewport().setStyleSheet(f"background-color: {colors.background};")
        self._rebuild(keep_place=True)

    def apply_font(self, family: str, size: int, heading_family: str) -> None:
        """Body font (empty family = default) and the serif used for titles."""
        self._font_family, self._font_size, self._heading_family = family, size, heading_family
        self._rebuild(keep_place=True)

    def set_justified(self, enabled: bool) -> None:
        """Straight margins on both sides of paragraphs, like the editor."""
        self._justified = enabled
        self._rebuild(keep_place=True)

    def set_grid(self, enabled: bool) -> None:
        """Squares (True) or ruled lines (False) under the text, like the editor's paper."""
        self._grid = enabled
        self.viewport().update()

    def refresh(self) -> None:
        """Draw the same note again (its text changed, or the look did)."""
        self._rebuild(keep_place=True)

    def set_text(self, text: str) -> None:
        """Replace the text shown, keeping the reader's place when it is the same note."""
        self._text = text
        self._rebuild(keep_place=True)

    # --- Where the reader is ------------------------------------------------------------

    def reading_fraction(self) -> float:
        """How far through the note the middle of the screen is: 0.0 (start) to 1.0 (end)."""
        total = max(self.document().characterCount() - 1, 1)
        middle = QPoint(self.viewport().width() // 2, self.viewport().height() // 2)
        return min(max(self.cursorForPosition(middle).position() / total, 0.0), 1.0)

    def scroll_to_fraction(self, fraction: float) -> None:
        """Scroll so the text ``fraction`` of the way through the note is mid-screen."""
        total = max(self.document().characterCount() - 1, 1)
        cursor = QTextCursor(self.document())
        cursor.setPosition(int(min(max(fraction, 0.0), 1.0) * total))
        rect = self.cursorRect(cursor)
        bar = self.verticalScrollBar()
        bar.setValue(max(bar.value() + rect.top() - self.viewport().height() // 2, 0))

    # --- Drawing ------------------------------------------------------------------------

    def _body_font(self) -> QFont:
        font = QFont(self.font())
        if self._font_family:
            font.setFamily(self._font_family)
        font.setPointSize(self._font_size)
        return font

    def _rebuild(self, keep_place: bool = False) -> None:
        """Lay the whole note out again with the current text, colors, font and width."""
        fraction = self.reading_fraction() if keep_place else 0.0
        font = self._body_font()
        self.setFont(font)
        document = self.document()
        document.clear()
        document.setDefaultFont(font)
        self._built_width = self._usable_width()
        self._built_viewport = self.viewport().width()

        ratio = self.devicePixelRatioF()
        text_color = self._colors.text if self._colors else "#000000"
        points = float(self._font_size)

        def draw(latex: str, display: bool) -> RenderedFormula:
            size = points * (BLOCK_FORMULA_SCALE if display else INLINE_FORMULA_SCALE)
            return render_formula(latex, font_size=size, color=text_color, dpi=int(96 * ratio))

        pixel_size = points * 96 / 72
        content = build_preview(
            self._text,
            draw=draw,
            inline_max_height=int(pixel_size * INLINE_MAX_EM * ratio),
            note=self._note,
            root=self._root,
        )
        self._content = content
        document.setMarkdown(content.markdown)  # clears the document, so pictures come after
        self._register_pictures(document, content, ratio)
        document.markContentsDirty(0, document.characterCount())  # lay out with the pictures
        self._style_blocks(document, content)
        self._style_tables(document)
        if self._colors is not None:
            style_code(document, self._colors)
        fit_to_rows(document, self._row_height())
        if keep_place:
            self.scroll_to_fraction(fraction)

    def _row_height(self) -> int:
        """Height of one row of the ruled paper: a line of the body text, in whole pixels."""
        return int(layout_line_height(self._body_font()))

    def _usable_width(self) -> int:
        """Room for a picture: the page minus its margins and the scroll bar that may appear.

        It is taken from the widget's own width, not the viewport's: the viewport shrinks when
        the scroll bar appears, and that must never look like a resize (the page would be drawn
        again in a loop while scrolling).
        """
        bar = self.verticalScrollBar().sizeHint().width()
        return max(self.width() - 2 * DOCUMENT_MARGIN - bar, 120)

    def _register_pictures(
        self, document: QTextDocument, content: PreviewContent, ratio: float
    ) -> None:
        """Hand the formula and image pictures to the document under their placeholder names."""
        resource = QTextDocument.ResourceType.ImageResource
        limit = int(self._usable_width() * ratio)
        for address, picture in content.formulas.items():
            drawn = QImage()
            if drawn.loadFromData(picture.png):
                drawn.setDevicePixelRatio(ratio)
                document.addResource(resource, QUrl(address), _fit(drawn, limit, ratio))
        for address, path in content.images.items():
            loaded = _load_image(path)
            if loaded is not None:
                loaded.setDevicePixelRatio(1.0)
                document.addResource(resource, QUrl(address), _fit(loaded, limit, 1.0))

    def _style_blocks(self, document: QTextDocument, content: PreviewContent) -> None:
        """Center block formulas, color and set the title font, justify paragraphs."""
        cursor = QTextCursor(document)
        cursor.beginEditBlock()
        block = document.begin()
        while block.isValid():
            self._style_block(cursor, block, content)
            block = block.next()
        cursor.endEditBlock()

    def _style_block(self, cursor: QTextCursor, block: QTextBlock, content: PreviewContent) -> None:
        """Style one block: headings, lone pictures, special blocks and plain paragraphs."""
        cursor.setPosition(block.position())
        level = block.blockFormat().headingLevel()
        picture = _only_picture(block)
        if picture is not None and picture.name() in content.block_formulas:
            centered = QTextBlockFormat()
            centered.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            cursor.mergeBlockFormat(centered)
            return
        if picture is None:
            self._align_inline_pictures(cursor, block)
        self._style_special_block(cursor, block)
        if level > 0 and self._colors is not None:
            heading = QTextCharFormat()
            heading.setFontFamilies([self._heading_family])
            heading.setForeground(QColor(self._colors.heading))
            cursor.setPosition(
                block.position() + block.length() - 1, QTextCursor.MoveMode.KeepAnchor
            )
            cursor.mergeCharFormat(heading)
        elif self._justified and _is_plain_paragraph(block):
            justified = QTextBlockFormat()
            justified.setAlignment(Qt.AlignmentFlag.AlignJustify)
            cursor.mergeBlockFormat(justified)

    def _style_special_block(self, cursor: QTextCursor, block: QTextBlock) -> None:
        """A tinted background for code blocks and quotes; the muted color for quotes."""
        if self._colors is None:
            return
        fmt = block.blockFormat()
        shade = QTextBlockFormat()
        if fmt.hasProperty(QTextFormat.Property.BlockCodeFence) or fmt.hasProperty(
            QTextFormat.Property.BlockCodeLanguage
        ):
            shade.setBackground(QColor(self._colors.code_bg))
        elif fmt.hasProperty(QTextFormat.Property.BlockQuoteLevel):
            shade.setBackground(QColor(self._colors.math_bg))
            muted = QTextCharFormat()
            muted.setForeground(QColor(self._colors.quote))
            cursor.setPosition(block.position())
            cursor.setPosition(
                block.position() + block.length() - 1, QTextCursor.MoveMode.KeepAnchor
            )
            cursor.mergeCharFormat(muted)
        else:
            return
        cursor.setPosition(block.position())
        cursor.mergeBlockFormat(shade)

    def _style_tables(self, document: QTextDocument) -> None:
        """Thin lines in the page's border color and some room inside the cells."""
        if self._colors is None:
            return
        cursor = QTextCursor(document)
        block = document.begin()
        seen: set[int] = set()
        while block.isValid():
            cursor.setPosition(block.position())
            table = cursor.currentTable()
            if table is not None and _is_stray_empty_cell_block(block, table):
                block.setVisible(False)
            if table is not None:
                flat = QTextBlockFormat()
                flat.setTopMargin(0)  # Qt can hand the first cell the margins of the block before
                flat.setBottomMargin(0)
                cursor.mergeBlockFormat(flat)
            if table is not None and table.cellAt(cursor).row() == 0 and block.length() > 1:
                bold = QTextCharFormat()  # Qt can drop the header's bold in the first cell
                bold.setFontWeight(QFont.Weight.Bold)
                cursor.setPosition(
                    block.position() + block.length() - 1, QTextCursor.MoveMode.KeepAnchor
                )
                cursor.mergeCharFormat(bold)
                cursor.setPosition(block.position())
            if table is not None and id(table) not in seen:
                seen.add(id(table))
                fmt = table.format()
                fmt.setBorderBrush(QColor(self._colors.marker))
                fmt.setBorder(1)
                fmt.setCellPadding(6)
                fmt.setCellSpacing(0)
                fmt.setBorderCollapse(True)
                table.setFormat(fmt)
            block = block.next()

    @staticmethod
    def _align_inline_pictures(cursor: QTextCursor, block: QTextBlock) -> None:
        """Center inline formula pictures on the text line instead of sitting on its base."""
        iterator = block.begin()
        while not iterator.atEnd():
            fragment = iterator.fragment()
            image = fragment.charFormat().toImageFormat() if fragment.isValid() else None
            if image is not None and image.isValid() and image.name().startswith(FORMULA_PREFIX):
                middle = QTextImageFormat(image)
                middle.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignMiddle)
                cursor.setPosition(fragment.position())
                cursor.setPosition(
                    fragment.position() + fragment.length(), QTextCursor.MoveMode.KeepAnchor
                )
                cursor.setCharFormat(middle)
            iterator += 1

    def paintEvent(self, event: QPaintEvent) -> None:
        """Draw the notebook paper (grid or rules, and the margin line) under the text."""
        if self._colors is not None and self.viewport().width() > 0:
            painter = QPainter(self.viewport())
            rect = event.rect()
            shift = -self.verticalScrollBar().value()
            if self._grid:
                self._paint_grid(painter, rect, shift)
            else:
                self._paint_rules(painter, rect, shift)
            painter.setPen(QColor(self._colors.margin))
            painter.drawLine(MARGIN_LINE_X, rect.top(), MARGIN_LINE_X, rect.bottom())
            painter.end()  # must finish before the base class paints on the same viewport
        super().paintEvent(event)

    def _paint_grid(self, painter: QPainter, rect: QRect, shift: int) -> None:
        """Squares of 20 px that scroll together with the text."""
        assert self._colors is not None
        painter.setPen(QColor(self._colors.grid))
        left, right, top, bottom = rect.left(), rect.right(), rect.top(), rect.bottom()
        size = 20
        x = left - (left % size)
        while x <= right:
            painter.drawLine(x, top, x, bottom)
            x += size
        y = top - ((top - shift) % size)
        while y <= bottom:
            painter.drawLine(left, y, right, y)
            y += size

    def _paint_rules(self, painter: QPainter, rect: QRect, shift: int) -> None:
        """Ruled paper like a real notebook: equally spaced lines down the whole page.

        The text is laid out on the rows (see ``preview_rows``), so every line of text sits on
        one of these rules.
        """
        assert self._colors is not None
        painter.setPen(QColor(self._colors.rule))
        pitch = self._row_height()
        anchor = DOCUMENT_MARGIN + pitch + shift  # the bottom of the first row
        for y in uniform_rules(anchor, pitch, rect.top(), rect.bottom() + 1):
            painter.drawLine(rect.left(), y - 1, rect.right(), y - 1)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Remember where the button went down, to tell a click from selecting text."""
        super().mousePressEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_at = event.position().toPoint()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """A plain click (no dragging, nothing selected) asks to edit at that spot."""
        super().mouseReleaseEvent(event)
        pressed, self._press_at = self._press_at, None
        if (
            not self.click_to_edit
            or pressed is None
            or event.button() != Qt.MouseButton.LeftButton
            or (event.position().toPoint() - pressed).manhattanLength() > 4
            or self.textCursor().hasSelection()
        ):
            return
        self.edit_requested.emit(self.source_index_at(pressed))

    def source_index_at(self, point: QPoint) -> int:
        """The index in the note's text that the spot ``point`` of the page shows."""
        cursor = self.cursorForPosition(point)
        content = self._content
        if content is not None:
            for position in (cursor.position(), cursor.position() - 1):
                spot = QTextCursor(self.document())
                spot.setPosition(max(position, 0) + 1)  # a cursor reports the char before it
                picture = spot.charFormat()
                if picture.isImageFormat():
                    name = picture.toImageFormat().name()
                    if name in content.positions:
                        return content.positions[name]
        total = max(self.document().characterCount() - 1, 1)
        shown = cursor.block().text()
        return locate_in_source(
            self._text, shown, cursor.positionInBlock(), cursor.position() / total
        )

    def showEvent(self, event: QShowEvent) -> None:
        """The width is only known once the page is on screen: fit the pictures to it."""
        super().showEvent(event)
        QTimer.singleShot(0, self._redraw_after_show)

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Pictures are sized to the width, so draw again once the resizing settles."""
        super().resizeEvent(event)
        if self.document().characterCount() > 1:
            self._resize_timer.start()

    def _redraw_after_show(self) -> None:
        """Once on screen the page may be wider or narrower than when it was first laid out."""
        if abs(self.viewport().width() - self._built_viewport) > 8:
            self._rebuild(keep_place=True)

    def _redraw_for_new_width(self) -> None:
        # The widget's own width, not the viewport's: the viewport shrinks when the scroll bar
        # appears, which would look like a resize and redraw the page in a loop while scrolling.
        if abs(self._usable_width() - self._built_width) > 8:
            self._rebuild(keep_place=True)


def _load_image(path: Path) -> QImage | None:
    """The picture in ``path``, or ``None`` when it cannot be read or is huge."""
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    size = reader.size()
    if size.isValid() and size.width() * size.height() > _MAX_IMAGE_PIXELS:
        return None
    image = reader.read()
    return None if image.isNull() else image


def _fit(image: QImage, limit: int, ratio: float) -> QImage:
    """``image`` scaled down to at most ``limit`` device pixels wide (never enlarged)."""
    if image.isNull() or image.width() <= limit:
        return image
    scaled = image.scaledToWidth(limit, Qt.TransformationMode.SmoothTransformation)
    scaled.setDevicePixelRatio(ratio)
    return scaled


def _only_picture(block: QTextBlock) -> QTextImageFormat | None:
    """The picture's format when the block holds one picture and nothing else."""
    iterator = block.begin()
    found: QTextImageFormat | None = None
    while not iterator.atEnd():
        fragment = iterator.fragment()
        image = fragment.charFormat().toImageFormat()
        if image.isValid():
            if found is not None:
                return None
            found = image
        elif fragment.text().strip():
            return None
        iterator += 1
    return found


def _is_stray_empty_cell_block(block: QTextBlock, table: QTextTable) -> bool:
    """True for an empty paragraph that Qt puts before the text of a cell (after a code block)."""
    if block.text():
        return False
    following = block.next()
    if not following.isValid():
        return False
    other = QTextCursor(following)
    if other.currentTable() is not table:
        return False
    here = QTextCursor(block)
    first, second = table.cellAt(here), table.cellAt(other)
    return (first.row(), first.column()) == (second.row(), second.column())


def _in_table(block: QTextBlock) -> bool:
    """True for a block that sits in a table cell."""
    return QTextCursor(block).currentTable() is not None


def _is_plain_paragraph(block: QTextBlock) -> bool:
    """A normal paragraph: not a list item, quote, code block or table cell."""
    fmt = block.blockFormat()
    return (
        not block.textList()
        and not fmt.hasProperty(QTextFormat.Property.BlockCodeFence)
        and not fmt.hasProperty(QTextFormat.Property.BlockQuoteLevel)
        and not fmt.hasProperty(QTextFormat.Property.BlockCodeLanguage)
        and block.text().strip() != ""
        and QTextCursor(block).currentTable() is None
    )
