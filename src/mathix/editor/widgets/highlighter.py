# SPDX-License-Identifier: GPL-3.0-only
"""Qt syntax highlighter: turns Markdown style names into fonts and colors.

What each piece of text IS comes from ``scan_line`` (editor/markdown/highlighting,
no Qt). This class only decides how each style LOOKS, using an EditorPalette.
"""

from __future__ import annotations

from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QFontMetricsF,
    QGuiApplication,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextDocument,
)

from mathix.editor.markdown.highlighting import scan_line, style_runs
from mathix.editor.palette import GRUVBOX_DARK, EditorPalette
from mathix.editor.typography import title_scales

# Heading size relative to the normal text size.
# Ruled paper needs every line to be a whole number of rows tall, and a line is as tall as its
# tallest font. So ordinary text, code and the small headings (### and below) are sized to have
# the same line height as the body text (one row), and "# " and "## " titles are made exactly
# two rows tall: the space after the hashes is drawn in a big invisible font that sets the
# line height, while the title itself is drawn at its own size on the lower rule.
_FIT_LIMITS = (0.8, 1.25)  # never shrink or grow a font by more than this to fit
_TITLE_ROWS = 2.0


def _fitted_size(
    family: str, points: float, reference: QFont, *, rows: float = 1.0, bold: bool = False
) -> float:
    """The point size at which ``family`` is ``rows`` times as tall per line as ``reference``."""
    probe = QFont(family)
    probe.setBold(bold)
    probe.setPointSizeF(points)
    height = QFontMetricsF(probe).lineSpacing()
    wanted = QFontMetricsF(reference).lineSpacing() * rows
    if height <= 0 or wanted <= 0:
        return points * rows
    low, high = _FIT_LIMITS
    return max(points * low * rows, min(points * high * rows, points * wanted / height))


# Code is drawn at this fraction of a text row, so a block of code does not look bigger than
# the text around it (the fixed-width font would otherwise match the row height exactly).
_CODE_ROWS = 0.85


def _mono_family() -> str:
    """The system's fixed-width font (the plain name "Monospace" is not found on every system)."""
    return QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family() or "Monospace"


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
    family: str | None = None,
) -> QTextCharFormat:
    """Build a Qt text format from the given color and font options."""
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
        fmt.setFontFamilies([_mono_family()])
    if size:
        fmt.setFontPointSize(size)
    if family:
        fmt.setFontFamilies([family])
    return fmt


class MarkdownHighlighter(QSyntaxHighlighter):
    """Shows Markdown formatting while the text stays plain Markdown.

    Headings are bigger, bold/italic look bold/italic (the ``**`` and ``*``
    marks are dimmed), math, code and links get their own colors.
    """

    def __init__(self, document: QTextDocument, palette: EditorPalette = GRUVBOX_DARK) -> None:
        super().__init__(document)
        self._base_size: float = 0.0  # 0 = use the document's font size
        self._heading_family = ""  # "" = the same font as the text
        self._body_family = ""  # "" = the application font
        self._body_line = 0.0  # height of one line of text, in pixels
        self._strut = QTextCharFormat()  # the invisible font that makes titles two rows tall
        self._palette = palette
        self._formats = self._build_formats(palette)
        self._merged: dict[tuple[str, ...], QTextCharFormat] = {}  # style combos, built once

    def set_body_font(self, family: str, points: float) -> None:
        """Tell the highlighter the editor's font, so headings and code can match its height."""
        if family == self._body_family and points == self._base_size:
            return
        self._body_family, self._base_size = family, points
        self.set_palette(self._palette)

    def set_heading_family(self, family: str) -> None:
        """Draw headings in this font family ("" = like the rest of the text) and redraw."""
        if family == self._heading_family:
            return
        self._heading_family = family
        self.set_palette(self._palette)

    def body_line_height(self) -> float:
        """Height in pixels of one ordinary line: the distance between two rules."""
        return self._body_line

    def set_palette(self, palette: EditorPalette) -> None:
        """Switch colors and redraw the whole document."""
        self._palette = palette
        self._formats = self._build_formats(palette)
        self._merged = {}
        self.rehighlight()

    def _build_formats(self, p: EditorPalette) -> dict[str, QTextCharFormat]:
        """Create every text style from the palette and the current fonts."""
        document = self.document()
        base = document.defaultFont().pointSizeF() if document is not None else 11.0
        base = self._base_size or (base if base > 0 else 11.0)
        reference = QFont(self._body_family or QGuiApplication.font().family())
        reference.setPointSizeF(base)
        self._body_line = QFontMetricsF(reference).lineSpacing()
        family = self._heading_family or reference.family()
        fitted = _fitted_size(family, base, reference, bold=True)  # one row, like the text
        title_fit = _fitted_size(family, base, reference, rows=_TITLE_ROWS, bold=True)
        strut = _fitted_size(family, base, reference, rows=_TITLE_ROWS)
        code_size = _fitted_size(_mono_family(), base, reference, rows=_CODE_ROWS)
        scales = title_scales()  # title size, in times the text size
        formats = {}
        for level in range(1, 7):
            name = f"h{level}"
            size = min(base * scales[name], title_fit) if name in scales else fitted
            formats[name] = _fmt(p.heading, bold=True, size=size, family=family)
        self._strut = _fmt(p.marker, size=strut, family=family)
        formats.update(
            {
                "bold": _fmt(p.bold, bold=True),
                "italic": _fmt(p.italic, italic=True),
                "bold_italic": _fmt(p.bold, bold=True, italic=True),
                "strike": _fmt(strike=True),
                "marker": _fmt(p.marker),
                "list_marker": _fmt(p.list_marker, bold=True),
                "quote": _fmt(p.quote, italic=True, background=p.code_bg),
                "quote_marker": _fmt(p.list_marker, bold=True),
                "task_box": _fmt(p.list_marker, bold=True),
                "task_done": _fmt(p.link, bold=True),
                "table_row": _fmt(monospace=True, size=code_size),
                "table_bar": _fmt(p.list_marker, bold=True),
                "table_separator": _fmt(p.marker),
                "hr": _fmt(p.list_marker, bold=True),
                "link": _fmt(p.link, underline=True),
                "external_link": _fmt(p.external_link, underline=True),
                "image": _fmt(p.image, underline=True, italic=True),
                "math_inline": _fmt(p.math, italic=True),
                "math_block": _fmt(p.math, italic=True, background=p.math_bg),
                "code_inline": _fmt(p.code, background=p.code_bg, monospace=True, size=code_size),
                "code_block": _fmt(p.code, background=p.code_bg, monospace=True, size=code_size),
                # Code in a fenced block with a language (python, c). These reuse accent colors
                # every color scheme already has. Which color goes to which role was chosen so
                # strings, numbers and names stay apart from plain code in every scheme
                # (tests/unit/ui/test_code_colors.py checks it). Bold keywords and italic
                # comments tell them apart even in the one-color E-Ink scheme.
                "code_keyword": _fmt(p.link, bold=True),
                "code_string": _fmt(p.list_marker),
                "code_comment": _fmt(p.marker, italic=True),
                "code_number": _fmt(p.image),
                "code_builtin": _fmt(p.heading),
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
        if len(spans) == 1 and spans[0].style in ("h1", "h2"):
            hashes = len(text) - len(text.lstrip("#"))
            if hashes < len(text) and text[hashes] in " \t":
                self.setFormat(hashes, 1, self._strut)  # the invisible space sets the height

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
