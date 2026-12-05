# SPDX-License-Identifier: GPL-3.0-only
"""Qt syntax highlighter: turns Markdown style names into fonts and colors.

What each piece of text IS comes from ``scan_line`` (editor/markdown/highlighting,
no Qt). This class only decides how each style LOOKS, using an EditorPalette.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QTextDocument

from mathix.editor.markdown.highlighting import scan_line
from mathix.editor.palette import GRUVBOX_DARK, EditorPalette

# Heading size relative to the normal text size.
_HEADING_SCALE = {1: 1.7, 2: 1.45, 3: 1.25, 4: 1.1, 5: 1.0, 6: 1.0}


def _fmt(  # noqa: PLR0913 - one option per text-format property
    color: str | None = None,
    *,
    bold: bool = False,
    italic: bool = False,
    underline: bool = False,
    strike: bool = False,
    background: str | None = None,
    monospace: bool = False,
    size: float | None = None,
) -> QTextCharFormat:
    fmt = QTextCharFormat()
    if color:
        fmt.setForeground(QColor(color))
    if background:
        fmt.setBackground(QColor(background))
    if bold:
        fmt.setFontWeight(QFont.Weight.Bold)
    if italic:
        fmt.setFontItalic(True)
    if underline:
        fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)
    if strike:
        fmt.setFontStrikeOut(True)
    if monospace:
        fmt.setFontFamilies(["Monospace"])
    if size:
        fmt.setFontPointSize(size)
    return fmt


class MarkdownHighlighter(QSyntaxHighlighter):
    """Shows Markdown formatting while the text stays plain Markdown.

    Headings are bigger, bold/italic look bold/italic (the ``**`` and ``*``
    marks are dimmed), math, code and links get their own colors.
    """

    def __init__(self, document: QTextDocument, palette: EditorPalette = GRUVBOX_DARK) -> None:
        super().__init__(document)
        self._base_size: float = 0.0  # 0 = use the document's font size
        self._palette = palette
        self._formats = self._build_formats(palette)

    def set_base_font_size(self, points: float) -> None:
        """Set the normal text size (headings are scaled from it) and redraw."""
        self._base_size = points
        self.set_palette(self._palette)

    def set_palette(self, palette: EditorPalette) -> None:
        """Switch colors and redraw the whole document."""
        self._palette = palette
        self._formats = self._build_formats(palette)
        self.rehighlight()

    def _build_formats(self, p: EditorPalette) -> dict[str, QTextCharFormat]:
        document = self.document()
        base = document.defaultFont().pointSizeF() if document is not None else 11.0
        base = self._base_size or (base if base > 0 else 11.0)
        formats = {
            f"h{level}": _fmt(p.heading, bold=True, size=base * scale)
            for level, scale in _HEADING_SCALE.items()
        }
        formats.update(
            {
                "bold": _fmt(p.bold, bold=True),
                "italic": _fmt(p.italic, italic=True),
                "bold_italic": _fmt(p.bold, bold=True, italic=True),
                "strike": _fmt(strike=True),
                "marker": _fmt(p.marker),
                "list_marker": _fmt(p.list_marker, bold=True),
                "quote": _fmt(p.quote, italic=True),
                "link": _fmt(p.link, underline=True),
                "external_link": _fmt(p.external_link, underline=True),
                "math_inline": _fmt(p.math, italic=True),
                "math_block": _fmt(p.math, italic=True, background=p.math_bg),
                "code_inline": _fmt(p.code, background=p.code_bg, monospace=True),
                "code_block": _fmt(p.code, background=p.code_bg, monospace=True),
            }
        )
        return formats

    def highlightBlock(self, text: str) -> None:
        """Format one line (called by Qt whenever the line changes)."""
        spans, new_state = scan_line(text, max(self.previousBlockState(), 0))
        self.setCurrentBlockState(new_state)
        for span in spans:
            fmt = self._formats.get(span.style)
            if fmt is None:
                continue
            # Merge on top of what is already there so a dimmed "**" marker keeps
            # the bold weight and a heading keeps its size.
            for index in range(span.start, span.start + span.length):
                merged = QTextCharFormat(self.format(index))
                merged.merge(fmt)
                self.setFormat(index, 1, merged)
