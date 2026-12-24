# SPDX-License-Identifier: GPL-3.0-only
"""Fixed-width font and Python/C colors for the code in the read-only preview.

Code blocks (and ``inline code``) are drawn with the system's fixed-width font. A block opened
with ```python or ```c is colored with the same rules as the editor (``code_languages``), so the
two views agree. Only the preview's own copy of the text is styled; no note is changed.
"""

from __future__ import annotations

from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QTextBlock,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFormat,
)

from mathix.editor.markdown.code_languages import (
    BUILTIN,
    COMMENT,
    KEYWORD,
    NUMBER,
    STRING,
    language_from_fence,
    scan_code_line,
)
from mathix.editor.palette import EditorPalette

_LINE_BREAK = "\u2028"  # Qt's soft line break inside one block


def mono_family() -> str:
    """The system's fixed-width font family."""
    return QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family() or "Monospace"


def is_code_block(block: QTextBlock) -> bool:
    """True for a line of a fenced code block."""
    fmt = block.blockFormat()
    return fmt.hasProperty(QTextFormat.Property.BlockCodeFence) or fmt.hasProperty(
        QTextFormat.Property.BlockCodeLanguage
    )


def _style_formats(colors: EditorPalette) -> dict[str, QTextCharFormat]:
    """How each style name from ``code_languages`` looks, in the page's colors."""
    keyword = QTextCharFormat()
    keyword.setForeground(QColor(colors.link))
    keyword.setFontWeight(QFont.Weight.Bold)
    string = QTextCharFormat()
    string.setForeground(QColor(colors.list_marker))
    comment = QTextCharFormat()
    comment.setForeground(QColor(colors.marker))
    comment.setFontItalic(True)
    number = QTextCharFormat()
    number.setForeground(QColor(colors.image))
    builtin = QTextCharFormat()
    builtin.setForeground(QColor(colors.heading))
    return {
        KEYWORD: keyword,
        STRING: string,
        COMMENT: comment,
        NUMBER: number,
        BUILTIN: builtin,
    }


def style_code(document: QTextDocument, colors: EditorPalette) -> None:
    """Fixed-width font for all code, and colors for Python and C blocks."""
    family = mono_family()
    formats = _style_formats(colors)
    cursor = QTextCursor(document)
    cursor.beginEditBlock()
    sub = 0
    block = document.begin()
    while block.isValid():
        if is_code_block(block):
            language = language_from_fence(
                "```" + block.blockFormat().stringProperty(QTextFormat.Property.BlockCodeLanguage)
            )
            sub = _style_code_block(
                cursor,
                block,
                family=family,
                language=language,
                sub=sub,
                formats=formats,
                colors=colors,
            )
        else:
            sub = 0
            _mono_inline_code(cursor, block, family, colors)
        block = block.next()
    cursor.endEditBlock()


def _style_code_block(  # noqa: PLR0913 - one value per thing a block needs
    cursor: QTextCursor,
    block: QTextBlock,
    *,
    family: str,
    language: int,
    sub: int,
    formats: dict[str, QTextCharFormat],
    colors: EditorPalette,
) -> int:
    """Font and colors for one code block; returns what its last line left open."""
    base = QTextCharFormat()
    base.setFontFamilies([family])
    base.setForeground(QColor(colors.code))
    cursor.setPosition(block.position())
    cursor.setPosition(block.position() + block.length() - 1, QTextCursor.MoveMode.KeepAnchor)
    cursor.mergeCharFormat(base)
    offset = 0
    for line in block.text().split(_LINE_BREAK):
        spans, sub = scan_code_line(line, language, sub)
        for start, length, style in spans:
            fmt = formats.get(style)
            if fmt is None:
                continue
            cursor.setPosition(block.position() + offset + start)
            cursor.setPosition(
                block.position() + offset + start + length, QTextCursor.MoveMode.KeepAnchor
            )
            cursor.mergeCharFormat(fmt)
        offset += len(line) + 1
    return sub


def _mono_inline_code(
    cursor: QTextCursor, block: QTextBlock, family: str, colors: EditorPalette
) -> None:
    """Fixed-width font and the code color for `inline code` in an ordinary block."""
    iterator = block.begin()
    while not iterator.atEnd():
        fragment = iterator.fragment()
        if fragment.isValid() and fragment.charFormat().fontFixedPitch():
            fmt = QTextCharFormat()
            fmt.setFontFamilies([family])
            fmt.setForeground(QColor(colors.code))
            fmt.setBackground(QColor(colors.code_bg))
            cursor.setPosition(fragment.position())
            cursor.setPosition(
                fragment.position() + fragment.length(), QTextCursor.MoveMode.KeepAnchor
            )
            cursor.mergeCharFormat(fmt)
        iterator += 1
