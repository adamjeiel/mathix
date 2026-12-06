# SPDX-License-Identifier: GPL-3.0-only
"""Reading matrices, cases and align out of LaTeX (no matplotlib involved)."""

from __future__ import annotations

import pytest

from mathix.math.rendering.errors import FormulaRenderError
from mathix.math.rendering.grid import Fence, GridPiece, TextPiece, split_pieces


def test_plain_formula_is_one_text_piece() -> None:
    assert split_pieces(r"\frac{a}{b}") == [TextPiece(r"\frac{a}{b}")]


def test_matrix_between_text() -> None:
    pieces = split_pieces(r"A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix} + B")
    assert pieces[0] == TextPiece("A =")
    assert pieces[2] == TextPiece("+ B")
    grid = pieces[1]
    assert isinstance(grid, GridPiece)
    assert grid.rows == (("1", "2"), ("3", "4"))
    assert grid.style.fence is Fence.PAREN


def test_trailing_row_break_and_row_spacing_are_ignored() -> None:
    (grid,) = split_pieces(r"\begin{cases} a & b \\[2pt] c & d \\ \end{cases}")
    assert isinstance(grid, GridPiece)
    assert grid.rows == (("a", "b"), ("c", "d"))


def test_escaped_ampersand_stays_in_the_cell() -> None:
    (grid,) = split_pieces(r"\begin{matrix} a \& b & c \end{matrix}")
    assert isinstance(grid, GridPiece)
    assert grid.rows == ((r"a \& b", "c"),)


@pytest.mark.parametrize(
    "latex",
    [
        r"\begin{tabular}{c} a \end{tabular}",  # unknown environment
        r"\begin{pmatrix} a",  # no \end
        r"\end{pmatrix}",  # no \begin
        r"\begin{pmatrix} \begin{pmatrix} a \end{pmatrix} \end{pmatrix}",  # nested
        r"\begin{pmatrix} \\ \end{pmatrix}",  # empty
    ],
)
def test_unsupported_input_raises(latex: str) -> None:
    with pytest.raises(FormulaRenderError):
        split_pieces(latex)
