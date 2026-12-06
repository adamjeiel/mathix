# SPDX-License-Identifier: GPL-3.0-only
"""Drawing formulas for real (needs matplotlib, skipped when it is missing)."""

from __future__ import annotations

import pytest

pytest.importorskip("matplotlib")

from mathix.math.rendering import FormulaRenderError, clear_cache, render

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@pytest.fixture(autouse=True)
def _fresh_cache() -> None:
    clear_cache()


def test_formula_becomes_a_png_with_its_size() -> None:
    result = render(r"\frac{a+b}{c}", font_size=16, color="#ebdbb2", dpi=96)
    assert result.png.startswith(PNG_SIGNATURE)
    assert result.width > 10
    assert result.height > 10


@pytest.mark.parametrize(
    "latex",
    [
        r"\int_0^1 x^2\,dx = \frac13",
        r"\sum_{i=0}^{n} x_i",
        r"\vec{F} = m\vec{a}",
        r"A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}",
        r"\begin{bmatrix} a & b \\ c & d \end{bmatrix}",
        r"\begin{vmatrix} a & b \\ c & d \end{vmatrix}",
        r"f(x)=\begin{cases} x & x>0 \\ 0 & x\le 0 \end{cases}",
        r"\begin{aligned} a &= b + c \\ d &= e \end{aligned}",
        r"\displaystyle \lim_{x \to 0} \frac{\sin x}{x}",
    ],
)
def test_typical_engineering_formulas_are_drawn(latex: str) -> None:
    assert render(latex, font_size=14, color="#000000", dpi=96).png.startswith(PNG_SIGNATURE)


def test_a_bigger_matrix_is_a_bigger_picture() -> None:
    small = render(r"\begin{pmatrix} 1 \\ 2 \end{pmatrix}", font_size=16, color="#000", dpi=96)
    big = render(
        r"\begin{pmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \\ 7 & 8 & 9 \end{pmatrix}",
        font_size=16,
        color="#000",
        dpi=96,
    )
    assert big.width > small.width
    assert big.height > small.height


def test_higher_dpi_gives_more_pixels() -> None:
    low = render("x^2", font_size=16, color="#000", dpi=96)
    high = render("x^2", font_size=16, color="#000", dpi=192)
    assert high.width > low.width
    assert high.height > low.height


def test_same_request_is_answered_from_the_cache() -> None:
    first = render("x^2", font_size=16, color="#000", dpi=96)
    assert render("x^2", font_size=16, color="#000", dpi=96) is first


@pytest.mark.parametrize(
    "latex",
    [
        "",
        "   ",
        r"\frac{a}{",  # unbalanced braces
        r"\notacommand{x}",  # unknown command
        r"\begin{tabular}{c} a \end{tabular}",  # unsupported environment
        "x" * 2001,  # too long
    ],
)
def test_formulas_that_cannot_be_drawn_raise_the_one_error(latex: str) -> None:
    with pytest.raises(FormulaRenderError):
        render(latex, font_size=16, color="#000", dpi=96)


def test_bad_size_raises() -> None:
    with pytest.raises(FormulaRenderError):
        render("x", font_size=0, color="#000", dpi=96)
