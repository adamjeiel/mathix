# SPDX-License-Identifier: GPL-3.0-only
"""Draw a LaTeX formula as a PNG with matplotlib's mathtext (docs/decisions/0002).

This is the only door the rest of the app uses: :func:`render`. It has no Qt in it and
imports matplotlib only when the first formula is drawn, so the application starts
without paying for it.

How a formula is drawn:
1. ``grid.split_pieces`` cuts it into plain math and grids (matrices, ``cases``, ``align``).
2. Plain math is measured and drawn by mathtext (Computer Modern look).
3. Each grid is laid out here (cells in columns, brackets from ``fences.py``).
4. Everything sits side by side on one baseline, in one transparent PNG.
"""

from __future__ import annotations

import io
import math
import re
import struct
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import import_module
from typing import Any

from mathix.math.rendering.errors import FormulaRenderError
from mathix.math.rendering.fences import (
    Polyline,
    fence_width,
    has_left,
    has_right,
    left_fence,
    right_fence,
)
from mathix.math.rendering.grid import Align, GridPiece, Piece, TextPiece, split_pieces

MAX_LATEX_LENGTH = 2000
_CACHE_SIZE = 128

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
# ``text.usetex`` is forced off: a matplotlibrc of the user (or MATPLOTLIBRC) could turn it on,
# and then every formula would run an external ``latex`` program on text from the notes.
_MATHTEXT_SETTINGS = {"mathtext.fontset": "cm", "text.usetex": False}

# Largest picture accepted, in pixels at 96 dpi (scaled with ``dpi``). A formula such as
# ``\hspace{100000}x`` would otherwise ask matplotlib for an image millions of pixels wide.
MAX_WIDTH_PX = 4096
MAX_HEIGHT_PX = 1024

# Commands that mean "use a bigger/smaller style" and that mathtext does not know.
# Dropping them keeps the formula drawable; only the size of fractions and sums changes.
_STYLE_COMMANDS = re.compile(
    r"\\(?:displaystyle|textstyle|scriptstyle|limits|nolimits)(?![A-Za-z])"
)

# Common LaTeX spellings that mathtext only knows under another name.
_ALIASES = {
    "le": "leq",
    "ge": "geq",
    "land": "wedge",
    "lor": "vee",
    "lnot": "neg",
    "implies": "Longrightarrow",
    "iff": "Longleftrightarrow",
    "tfrac": "frac",
    "lvert": "vert",
    "rvert": "vert",
}
_ALIAS_RE = re.compile(r"\\(" + "|".join(_ALIASES) + r")(?![A-Za-z])")

# ``\frac13`` is valid LaTeX (one character per argument); mathtext wants braces.
_FRAC_SHORTHAND = re.compile(r"\\(d?frac)\s*([0-9A-Za-z])\s*([0-9A-Za-z])")

# Distances, as a fraction of the font size ("em").
_AXIS = 0.25  # height of the math axis above the baseline
_ROW_GAP = 0.4
_COLUMN_GAP = 1.0
_ALIGN_PAIR_GAP = 2.0  # between the ``&=`` pairs of ``align``
_FENCE_PADDING = 0.3
_FENCE_OVERSHOOT = 0.12
_PIECE_GAP = 0.2
_MIN_ROW_ASCENT = 0.7
_MIN_ROW_DESCENT = 0.2
_STROKE = 0.07


@dataclass(frozen=True, slots=True)
class RenderedFormula:
    """A drawn formula: a transparent PNG and its size in pixels."""

    png: bytes
    width: int
    height: int


def render(
    latex: str, *, font_size: float = 16.0, color: str = "#000000", dpi: int = 96
) -> RenderedFormula:
    """Draw ``latex`` (the text between the ``$`` signs, without them) as a PNG.

    Args:
        latex: the formula.
        font_size: size of the math in points.
        color: text color, any matplotlib color (``"#ebdbb2"``).
        dpi: pixels per inch. Use ``96 * devicePixelRatio`` so it is sharp on HiDPI screens.

    Raises:
        FormulaRenderError: the formula cannot be drawn; show the raw text instead.
    """
    cleaned = _STYLE_COMMANDS.sub("", latex).strip()
    cleaned = _ALIAS_RE.sub(lambda match: "\\" + _ALIASES[match.group(1)], cleaned)
    cleaned = _FRAC_SHORTHAND.sub(r"\\\1{\2}{\3}", cleaned)
    if not cleaned:
        raise FormulaRenderError("empty formula")
    if len(cleaned) > MAX_LATEX_LENGTH:
        raise FormulaRenderError("formula too long")
    if font_size <= 0 or dpi <= 0:
        raise FormulaRenderError("font size and dpi must be positive")
    return _render_cached(cleaned, float(font_size), color, int(dpi))


def clear_cache() -> None:
    """Forget every drawn formula (used by tests and when the theme changes)."""
    _render_cached.cache_clear()


@lru_cache(maxsize=_CACHE_SIZE)
def _render_cached(latex: str, font_size: float, color: str, dpi: int) -> RenderedFormula:
    try:
        return _draw(latex, font_size, color, dpi)
    except (ValueError, RuntimeError, OverflowError) as exc:  # matplotlib's parse errors
        raise FormulaRenderError(str(exc).strip() or "cannot draw this formula") from exc


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class _Box:
    """Something laid out. Coordinates are pixels from the box's left edge and baseline."""

    width: float
    ascent: float  # room above the baseline
    descent: float  # room below the baseline
    texts: list[tuple[float, float, str]] = field(default_factory=list)  # x, baseline, latex
    lines: list[Polyline] = field(default_factory=list)


class _Toolkit:
    """The few matplotlib objects the renderer needs, imported on first use."""

    def __init__(self, font_size: float, dpi: int) -> None:
        """Load matplotlib on first use and prepare the tools for measuring text."""
        try:
            # import_module keeps matplotlib out of the type checker (its stubs need numpy's,
            # which need a newer Python than we target) and out of start-up time.
            matplotlib = import_module("matplotlib")
            agg = import_module("matplotlib.backends.backend_agg")
            figure = import_module("matplotlib.figure")
            font_manager = import_module("matplotlib.font_manager")
            lines = import_module("matplotlib.lines")
        except ImportError as exc:
            raise FormulaRenderError("matplotlib is not installed") from exc
        self.rc_context = matplotlib.rc_context
        self.figure_class: Any = figure.Figure
        self.canvas_class: Any = agg.FigureCanvasAgg
        self.line_class: Any = lines.Line2D
        self.font_properties: Any = font_manager.FontProperties
        self.font_size = font_size
        self.dpi = dpi
        self.em = font_size * dpi / 72
        self._renderer = self.canvas_class(self.figure_class(dpi=dpi)).get_renderer()

    def measure(self, latex: str) -> tuple[float, float, float]:
        """Width, ascent and descent (pixels) of ``latex`` drawn by mathtext.

        Must run inside the ``rc_context``, and the font object is made here, every time:
        one made earlier remembers the default math font and gives wrong sizes.
        """
        if not latex:
            return 0.0, 0.0, 0.0
        width, height, descent = self._renderer.get_text_width_height_descent(
            f"${latex}$", self.font_properties(size=self.font_size), ismath=True
        )
        return width, height - descent, descent


def _text_box(tools: _Toolkit, piece: TextPiece) -> _Box:
    width, ascent, descent = tools.measure(piece.latex)
    return _Box(width, ascent, descent, texts=[(0.0, 0.0, piece.latex)])


def _grid_box(tools: _Toolkit, piece: GridPiece) -> _Box:
    """Measure a matrix or other grid and say how to draw it."""
    em = tools.em
    style = piece.style
    measured = [[tools.measure(cell) for cell in row] for row in piece.rows]
    column_count = max(len(row) for row in piece.rows)

    # Size of every column and row.
    column_widths = [0.0] * column_count
    for row in measured:
        for index, (width, _, _) in enumerate(row):
            column_widths[index] = max(column_widths[index], width)
    row_ascents = [max([_MIN_ROW_ASCENT * em, *(a for _, a, _ in row)]) for row in measured]
    row_descents = [max([_MIN_ROW_DESCENT * em, *(d for _, _, d in row)]) for row in measured]

    def gap_after(column: int) -> float:
        if style.tight:
            return 0.0 if column % 2 == 0 else _ALIGN_PAIR_GAP * em
        return _COLUMN_GAP * em

    column_x = []
    cursor = 0.0
    for column, width in enumerate(column_widths):
        column_x.append(cursor)
        cursor += width + (gap_after(column) if column < column_count - 1 else 0.0)
    cells_width = cursor

    # Vertical layout in grid coordinates (bottom = 0), then centered on the math axis.
    grid_height = sum(row_ascents) + sum(row_descents) + _ROW_GAP * em * (len(measured) - 1)
    shift = -(grid_height / 2 - _AXIS * em)  # grid bottom, relative to the baseline
    baselines = []
    top = grid_height
    for ascent, descent in zip(row_ascents, row_descents, strict=True):
        baselines.append(top - ascent + shift)
        top -= ascent + descent + _ROW_GAP * em

    overshoot = _FENCE_OVERSHOOT * em
    box = _Box(0.0, grid_height + shift + overshoot, -shift + overshoot)

    # Fences and padding.
    fence = style.fence
    side = fence_width(fence, em)
    padding = _FENCE_PADDING * em if fence.value != "none" else 0.0
    left_edge = side + padding if has_left(fence) else 0.0
    box.width = left_edge + cells_width + ((padding + side) if has_right(fence) else 0.0)
    bottom, top_y = shift - overshoot, shift + grid_height + overshoot
    if has_left(fence):
        box.lines += left_fence(fence, 0.0, bottom, top_y, side)
    if has_right(fence):
        box.lines += right_fence(fence, left_edge + cells_width + padding, bottom, top_y, side)

    # Cells.
    for row_index, cells in enumerate(piece.rows):
        for column, cell in enumerate(cells):
            if not cell:
                continue
            width = measured[row_index][column][0]
            room = column_widths[column] - width
            x = left_edge + column_x[column] + room * _alignment(piece, column)
            box.texts.append((x, baselines[row_index], cell))
    return box


def _alignment(piece: GridPiece, column: int) -> float:
    """0 pushes the cell to the left of its column, 1 to the right, 0.5 centers it."""
    style = piece.style
    if style.alternate_alignment:
        return 1.0 if column % 2 == 0 else 0.0
    return {Align.LEFT: 0.0, Align.CENTER: 0.5, Align.RIGHT: 1.0}[style.default_align]


def _layout(tools: _Toolkit, pieces: list[Piece]) -> list[_Box]:
    return [
        _text_box(tools, piece) if isinstance(piece, TextPiece) else _grid_box(tools, piece)
        for piece in pieces
    ]


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------


def _draw(latex: str, font_size: float, color: str, dpi: int) -> RenderedFormula:
    """Lay out the pieces of a formula side by side and draw them into one image."""
    pieces = split_pieces(latex)
    tools = _Toolkit(font_size, dpi)
    with tools.rc_context(_MATHTEXT_SETTINGS):
        boxes = _layout(tools, pieces)
        pad = math.ceil(4 * dpi / 96)
        gap = _PIECE_GAP * tools.em
        inner_width = sum(box.width for box in boxes) + gap * (len(boxes) - 1)
        ascent = max(box.ascent for box in boxes)
        descent = max(box.descent for box in boxes)
        width = math.ceil(inner_width + 2 * pad)
        height = math.ceil(ascent + descent + 2 * pad)
        if width > MAX_WIDTH_PX * dpi / 96 or height > MAX_HEIGHT_PX * dpi / 96:
            raise FormulaRenderError("the formula is too large to draw")

        figure = tools.figure_class(figsize=(width / dpi, height / dpi), dpi=dpi)
        tools.canvas_class(figure)
        figure.patch.set_alpha(0)
        origin_y = pad + descent
        stroke = _STROKE * font_size
        x_offset = float(pad)
        for box in boxes:
            for x, y, text in box.texts:
                figure.text(
                    (x_offset + x) / width,
                    (origin_y + y) / height,
                    f"${text}$",
                    fontsize=font_size,
                    color=color,
                    ha="left",
                    va="baseline",
                )
            for line in box.lines:
                figure.add_artist(
                    tools.line_class(
                        [(x_offset + px) / width for px, _ in line],
                        [(origin_y + py) / height for _, py in line],
                        transform=figure.transFigure,
                        color=color,
                        linewidth=stroke,
                        solid_capstyle="round",
                        solid_joinstyle="round",
                    )
                )
            x_offset += box.width + gap

        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", dpi=dpi, transparent=True)
    png = buffer.getvalue()
    return RenderedFormula(png, *_png_size(png))


def _png_size(png: bytes) -> tuple[int, int]:
    """Width and height from the PNG header (so no image library is needed)."""
    if not png.startswith(_PNG_SIGNATURE):
        raise FormulaRenderError("matplotlib did not produce a PNG")
    width, height = struct.unpack(">II", png[16:24])
    return int(width), int(height)
