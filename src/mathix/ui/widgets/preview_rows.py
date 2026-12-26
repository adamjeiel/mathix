# SPDX-License-Identifier: GPL-3.0-only
"""Puts the preview's text on the rows of the ruled paper, like a real notebook.

Every line of text gets the same fixed height (a title two rows), paragraphs are separated by
one blank row, and whatever is taller than a row (pictures, tables) is padded below to a
whole number of rows. So the rules, which are drawn at equal distances, always run under
the lines of text. Only the preview's own copy of the note is changed.
"""

from __future__ import annotations

from PySide6.QtGui import QTextBlock, QTextBlockFormat, QTextCursor, QTextDocument, QTextFormat

from mathix.ui.widgets.preview_code import is_code_block

_TITLE_LEVELS = (1, 2)  # "# " and "## " are two rows tall, like in the editor
_TOLERANCE = 0.5  # pixels


def fit_to_rows(document: QTextDocument, pitch: int) -> None:
    """Give every line the height of one row (a title two) and pad the rest to whole rows."""
    if pitch < 1:
        return
    cursor = QTextCursor(document)
    cursor.beginEditBlock()
    block = document.begin()
    while block.isValid():
        if not _in_table(block) and block.isVisible():
            cursor.setPosition(block.position())
            cursor.mergeBlockFormat(_row_format(block, pitch))
        block = block.next()
    cursor.endEditBlock()
    _space_tables(document, pitch)
    _pad_to_whole_rows(document, cursor, pitch)


def _space_tables(document: QTextDocument, pitch: int) -> None:
    """One blank row above each table, made by the table itself.

    The space cannot come from the block above: a code block or quote paints its background
    over its own margin, which would hide the top border of the table.
    """
    block = document.begin()
    seen: set[int] = set()
    while block.isValid():
        table = QTextCursor(block).currentTable()
        if table is not None and table.objectIndex() not in seen:
            seen.add(table.objectIndex())
            fmt = table.format()
            fmt.setTopMargin(float(pitch))
            fmt.setBottomMargin(0.0)
            table.setFormat(fmt)
        block = block.next()


def _row_format(block: QTextBlock, pitch: int) -> QTextBlockFormat:
    """Fixed line height, no space above and one blank row below the end of a group."""
    level = block.blockFormat().headingLevel()
    fmt = QTextBlockFormat()
    height = pitch * 2 if level in _TITLE_LEVELS else pitch
    # A line with a picture may be taller than a row: it keeps its own height (padded later).
    kind = (
        QTextBlockFormat.LineHeightTypes.MinimumHeight
        if _has_picture(block)
        else QTextBlockFormat.LineHeightTypes.FixedHeight
    )
    fmt.setLineHeight(float(height), kind.value)
    fmt.setTopMargin(0)
    ends_group = level == 0 and not _continues(block) and not _before_table(block)
    fmt.setBottomMargin(float(pitch) if ends_group else 0.0)
    return fmt


def _has_picture(block: QTextBlock) -> bool:
    """True when the block holds a picture (a formula or an image)."""
    iterator = block.begin()
    while not iterator.atEnd():
        fragment = iterator.fragment()
        if fragment.isValid() and fragment.charFormat().isImageFormat():
            return True
        iterator += 1
    return False


def _continues(block: QTextBlock) -> bool:
    """True when the next block belongs to the same list, code block or quote."""
    following = block.next()
    if not following.isValid() or _in_table(following):
        return False
    first, second = block.textList(), following.textList()
    if first is not None and second is not None:
        return bool(first.objectIndex() == second.objectIndex())
    if is_code_block(block) and is_code_block(following):
        return True
    quote = QTextFormat.Property.BlockQuoteLevel
    return block.blockFormat().hasProperty(quote) and following.blockFormat().hasProperty(quote)


def _before_table(block: QTextBlock) -> bool:
    """True when a table starts right after the block (the first hidden or real cell block)."""
    following = block.next()
    return following.isValid() and _in_table(following)


def _in_table(block: QTextBlock) -> bool:
    """True for a block that sits in a table cell."""
    return QTextCursor(block).currentTable() is not None


def _pad_to_whole_rows(document: QTextDocument, cursor: QTextCursor, pitch: int) -> None:
    """Add space below each top-level block so the next one starts on a rule."""
    layout = document.documentLayout()
    blocks = []
    block = document.begin()
    while block.isValid():
        if block.isVisible() and not _in_table(block):
            blocks.append(block)
        block = block.next()
    tops = [layout.blockBoundingRect(b).top() for b in blocks]
    cursor.beginEditBlock()
    for index, block in enumerate(blocks):
        if index + 1 < len(blocks):
            span = tops[index + 1] - tops[index]
        else:
            span = layout.blockBoundingRect(block).height() + block.blockFormat().bottomMargin()
        extra = (-span) % pitch
        if extra < _TOLERANCE or pitch - extra < _TOLERANCE:
            continue
        following = block.next()
        table = QTextCursor(following).currentTable() if following.isValid() else None
        if table is not None:  # the padding goes below the table, not into the block above it
            frame = table.format()
            frame.setBottomMargin(frame.bottomMargin() + extra)
            table.setFormat(frame)
            continue
        cursor.setPosition(block.position())
        fmt = QTextBlockFormat()
        fmt.setBottomMargin(block.blockFormat().bottomMargin() + extra)
        cursor.mergeBlockFormat(fmt)
    cursor.endEditBlock()
