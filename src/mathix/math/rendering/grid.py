# SPDX-License-Identifier: GPL-3.0-only
r"""Reading LaTeX grid environments (matrices, ``cases``, ``align``) without drawing.

matplotlib's mathtext cannot draw ``\begin{pmatrix} ... \end{pmatrix}``, so the renderer
splits a formula into pieces: plain math (drawn by mathtext) and grids (laid out by
``renderer.py``). This module only does the reading; it has no matplotlib in it, so it is
easy to test.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from mathix.math.rendering.errors import FormulaRenderError


class Fence(Enum):
    """What is drawn around a grid."""

    NONE = "none"
    PAREN = "paren"  # ( )
    BRACKET = "bracket"  # [ ]
    BRACE = "brace"  # { }
    BAR = "bar"  # | |
    DOUBLE_BAR = "double_bar"  # || ||
    LEFT_BRACE = "left_brace"  # { only on the left (cases)


class Align(Enum):
    """How the cells of a column sit inside it."""

    CENTER = "center"
    LEFT = "left"
    RIGHT = "right"


@dataclass(frozen=True, slots=True)
class EnvironmentStyle:
    """How one environment name is drawn."""

    fence: Fence
    alternate_alignment: bool  # align: right, left, right, left... per column
    default_align: Align
    tight: bool  # align puts no space between the two sides of a ``&``


ENVIRONMENTS: dict[str, EnvironmentStyle] = {
    "matrix": EnvironmentStyle(Fence.NONE, False, Align.CENTER, False),
    "pmatrix": EnvironmentStyle(Fence.PAREN, False, Align.CENTER, False),
    "bmatrix": EnvironmentStyle(Fence.BRACKET, False, Align.CENTER, False),
    "Bmatrix": EnvironmentStyle(Fence.BRACE, False, Align.CENTER, False),
    "vmatrix": EnvironmentStyle(Fence.BAR, False, Align.CENTER, False),
    "Vmatrix": EnvironmentStyle(Fence.DOUBLE_BAR, False, Align.CENTER, False),
    "cases": EnvironmentStyle(Fence.LEFT_BRACE, False, Align.LEFT, False),
    "align": EnvironmentStyle(Fence.NONE, True, Align.RIGHT, True),
    "align*": EnvironmentStyle(Fence.NONE, True, Align.RIGHT, True),
    "aligned": EnvironmentStyle(Fence.NONE, True, Align.RIGHT, True),
}


@dataclass(frozen=True, slots=True)
class TextPiece:
    """A stretch of ordinary math, drawn by mathtext."""

    latex: str


@dataclass(frozen=True, slots=True)
class GridPiece:
    """A grid of cells; ``rows[i][j]`` is the LaTeX of one cell."""

    name: str
    rows: tuple[tuple[str, ...], ...]

    @property
    def style(self) -> EnvironmentStyle:
        return ENVIRONMENTS[self.name]


Piece = TextPiece | GridPiece

_ENV_RE = re.compile(r"\\begin\{([^{}]+)\}(.*?)\\end\{\1\}", re.DOTALL)
_ROW_SPLIT_RE = re.compile(r"\\\\(?:\[[^\]]*\])?")  # ``\\`` and ``\\[2pt]``
_CELL_SPLIT_RE = re.compile(r"(?<!\\)&")  # an ``&`` that is not ``\&``


def split_pieces(latex: str) -> list[Piece]:
    """Cut a formula into plain-math pieces and grid pieces, in reading order.

    Raises:
        FormulaRenderError: unknown or nested environment, or a ``\\begin`` with no ``\\end``.
    """
    pieces: list[Piece] = []
    position = 0
    for match in _ENV_RE.finditer(latex):
        _append_text(pieces, latex[position : match.start()])
        pieces.append(_read_grid(match.group(1), match.group(2)))
        position = match.end()
    rest = latex[position:]
    if "\\begin" in rest or "\\end" in rest:
        raise FormulaRenderError("\\begin without a matching \\end")
    _append_text(pieces, rest)
    return pieces


def _append_text(pieces: list[Piece], text: str) -> None:
    text = text.strip()
    if text:
        pieces.append(TextPiece(text))


def _read_grid(name: str, body: str) -> GridPiece:
    if name not in ENVIRONMENTS:
        raise FormulaRenderError(f"environment not supported: {name}")
    if "\\begin" in body:
        raise FormulaRenderError("nested environments are not supported")
    rows = []
    for raw_row in _ROW_SPLIT_RE.split(body):
        if not raw_row.strip():
            continue  # the empty piece after a trailing ``\\``
        rows.append(tuple(cell.strip() for cell in _CELL_SPLIT_RE.split(raw_row)))
    if not rows:
        raise FormulaRenderError(f"empty {name} environment")
    return GridPiece(name, tuple(rows))
