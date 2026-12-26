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
    QTextLayout,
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


def _layout_extent(font: QFont) -> tuple[float, float]:
    """How far a line in ``font`` reaches above and below its baseline, as Qt lays it out."""
    layout = QTextLayout("Hgjy", font)
    layout.beginLayout()
    line = layout.createLine()
    line.setLineWidth(10_000)
    extent = (float(line.ascent()), float(line.descent()))
    layout.endLayout()
    return extent


def layout_line_height(font: QFont) -> float:
    """The height Qt really gives a line of text in ``font`` (a whole number of pixels)."""
    layout = QTextLayout("Hgjy", font)
    layout.beginLayout()
    line = layout.createLine()
    line.setLineWidth(10_000)
    height = line.height()
    layout.endLayout()
    return float(height)


def _fitted_size(
    family: str,
    points: float,
    reference: QFont,
    *,
    rows: float = 1.0,
    style: tuple[bool, bool] = (False, False),
) -> float:
    """The point size at which a line in ``family`` is exactly ``rows`` times the text's height.

    Lines are measured the way Qt lays them out (whole pixels), because a line that is one
    pixel taller than the others makes the ruled paper drift out of step. When no size gives
    exactly the wanted height, the biggest size that is not taller is used.
    """
    probe = QFont(family)
    probe.setBold(style[0])
    probe.setItalic(style[1])
    wanted = layout_line_height(reference) * rows
    probe.setPointSizeF(points)
    height = QFontMetricsF(probe).lineSpacing()
    if height <= 0 or wanted <= 0:
        return points * rows
    low, high = _FIT_LIMITS
    estimate = max(points * low * rows, min(points * high * rows, points * wanted / height))
    best = estimate
    best_gap = float("inf")
    for distance in range(0, 41):  # nearest to the estimate first
        for step in (distance, -distance):
            size = estimate + step * 0.1
            if size <= 0.5:
                continue
            probe.setPointSizeF(size)
            gap = wanted - layout_line_height(probe)
            if gap == 0:
                return size
            if 0 < gap < best_gap:
                best, best_gap = size, gap
    return best


# Code lines are one text row tall like every other line, so the ruled paper keeps its rhythm
# through a block of code or a table.
_CODE_ROWS = 1.0


def _mono_family() -> str:
    """The system's fixed-width font (the plain name "Monospace" is not found on every system)."""
    return QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family() or "Monospace"


_MONO_CANDIDATES = (
    "DejaVu Sans Mono",
    "Liberation Mono",
    "Noto Sans Mono",
    "Consolas",
    "Menlo",
    "Courier New",
    "Ubuntu Mono",
)


def _within_reach(
    family: str, size: float, reference: QFont, *, bold: bool = False, italic: bool = False
) -> float:
    """The biggest size, up to ``size``, that does not make a line of text taller.

    A line is as tall as its highest ascent plus its deepest descent, so bold, italic or
    fixed-width text next to ordinary text must stay within the text's own reach above and
    below the baseline.
    """
    above, below = _layout_extent(reference)
    probe = QFont(family)
    probe.setBold(bold)
    probe.setItalic(italic)
    for step in range(0, 60):
        probe.setPointSizeF(size - step * 0.1)
        ascent, descent = _layout_extent(probe)
        if ascent <= above and descent <= below:
            return size - step * 0.1
    return size * 0.8


def _strut_font(points: float, reference: QFont, family: str) -> tuple[str, float]:
    """An invisible font that makes a line exactly two rows tall (any installed font will do).

    The strut is never seen, so it can be any family that reaches the exact height; the
    title's own font is tried first.
    """
    candidates = [family, reference.family(), _mono_family(), *_MONO_CANDIDATES]
    candidates += QFontDatabase.families()[:80]
    wanted = layout_line_height(reference) * _TITLE_ROWS
    seen: set[str] = set()
    for name in candidates:
        if name in seen:
            continue
        seen.add(name)
        size = _fitted_size(name, points, reference, rows=_TITLE_ROWS)
        probe = QFont(name)
        probe.setPointSizeF(size)
        if layout_line_height(probe) == wanted:
            return name, size
    return family, _fitted_size(family, points, reference, rows=_TITLE_ROWS)


def _fitted_mono(points: float, reference: QFont) -> tuple[str, float]:
    """A fixed-width font and size whose line is exactly as tall as the text's, if one exists.

    A fixed-width font cannot always hit every pixel height (some skip from 21 to 23 px), and a
    line one pixel off makes the ruled paper drift. So the system's own font is tried first and
    then a few common ones; the first that fits exactly wins. If none does, the system font is
    used at the biggest size that is not taller than the text.
    """
    wanted = layout_line_height(reference)
    system = _mono_family()
    installed = set(QFontDatabase.families())
    for family in (system, *(name for name in _MONO_CANDIDATES if name in installed)):
        size = _fitted_size(family, points, reference, rows=_CODE_ROWS)
        probe = QFont(family)
        probe.setPointSizeF(size)
        if layout_line_height(probe) == wanted:
            return family, size
    return system, _fitted_size(system, points, reference, rows=_CODE_ROWS)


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
        default_family = document.defaultFont().family() if document is not None else ""
        reference = QFont(self._body_family or default_family or QGuiApplication.font().family())
        reference.setPointSizeF(base)
        self._body_line = layout_line_height(reference)
        family = self._heading_family or reference.family()
        fitted = _fitted_size(
            family, base, reference, style=(True, False)
        )  # one row, like the text
        title_fit = _fitted_size(family, base, reference, rows=_TITLE_ROWS, style=(True, False))
        strut_family, strut = _strut_font(base, reference, family)
        mono, code_size = _fitted_mono(base, reference)
        inline_size = _within_reach(mono, code_size, reference)
        text_family = reference.family()
        bold_size = _within_reach(text_family, base, reference, bold=True)
        italic_size = _within_reach(text_family, base, reference, italic=True)
        quote_size = _fitted_size(text_family, base, reference, style=(False, True))  # a full row
        both_size = _within_reach(text_family, base, reference, bold=True, italic=True)
        scales = title_scales()  # title size, in times the text size
        formats = {}
        for level in range(1, 7):
            name = f"h{level}"
            size = min(base * scales[name], title_fit) if name in scales else fitted
            formats[name] = _fmt(p.heading, bold=True, size=size, family=family)
        self._strut = _fmt(p.marker, size=strut, family=strut_family)
        formats.update(
            {
                "bold": _fmt(p.bold, bold=True, size=bold_size),
                "italic": _fmt(p.italic, italic=True, size=italic_size),
                "bold_italic": _fmt(p.bold, bold=True, italic=True, size=both_size),
                "strike": _fmt(strike=True),
                "marker": _fmt(p.marker),
                "list_marker": _fmt(p.list_marker, bold=True, size=bold_size),
                "quote": _fmt(p.quote, italic=True, background=p.code_bg, size=quote_size),
                "quote_marker": _fmt(p.list_marker),  # plain size, so a quote line is a full row
                "task_box": _fmt(p.list_marker, bold=True, size=bold_size),
                "task_done": _fmt(p.link, bold=True, size=bold_size),
                "table_row": _fmt(size=code_size, family=mono),
                "table_bar": _fmt(p.list_marker, bold=True, size=bold_size),
                "table_separator": _fmt(p.marker),
                "hr": _fmt(p.list_marker),  # a line of only dashes: plain size, so it is a full row
                "link": _fmt(p.link, underline=True),
                "external_link": _fmt(p.external_link, underline=True),
                "image": _fmt(p.image, underline=True, italic=True),
                "math_inline": _fmt(p.math, italic=True),
                "math_block": _fmt(p.math, italic=True, background=p.math_bg),
                "code_inline": _fmt(p.code, background=p.code_bg, size=inline_size, family=mono),
                "code_block": _fmt(p.code, background=p.code_bg, size=code_size, family=mono),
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
