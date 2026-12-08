# SPDX-License-Identifier: GPL-3.0-only
"""Qt syntax highlighter: turns Markdown style names into fonts and colors.

What each piece of text IS comes from ``scan_line`` (editor/markdown/highlighting,
no Qt). This class only decides how each style LOOKS, using an EditorPalette.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QTextDocument

from mathix.editor.markdown.highlighting import scan_line, style_runs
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
        self._merged: dict[tuple[str, ...], QTextCharFormat] = {}  # style combos, built once

    def set_base_font_size(self, points: float) -> None:
        """Set the normal text size (headings are scaled from it) and redraw."""
        if points == self._base_size:
            return  # nothing changed: do not re-read the whole document
        self._base_size = points
        self.set_palette(self._palette)

    def set_palette(self, palette: EditorPalette) -> None:
        """Switch colors and redraw the whole document."""
        self._palette = palette
        self._formats = self._build_formats(palette)
        self._merged = {}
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
        # One setFormat per stretch of equal styles (not one per character): a long line
        # of plain text costs nothing, and typing in a big note stays fast.
        for start, length, styles in style_runs(spans, len(text)):
            self.setFormat(start, length, self._format_for(styles))

    def _format_for(self, styles: tuple[str, ...]) -> QTextCharFormat:
        """The combined format of several styles, later ones added on top of earlier ones
        (so a dimmed ``**`` marker keeps the bold weight and a heading keeps its size)."""
        cached = self._merged.get(styles)
        if cached is None:
            cached = QTextCharFormat()
            for style in styles:
                fmt = self._formats.get(style)
                if fmt is not None:
                    cached.merge(fmt)
            self._merged[styles] = cached
        return cached
