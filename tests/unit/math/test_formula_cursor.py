# SPDX-License-Identifier: GPL-3.0-only
"""Which formula is the cursor in? Plain strings, no Qt."""

from __future__ import annotations

import pytest

from mathix.math.latex.cursor import (
    FormulaSpan,
    find_formula_at,
    index_to_utf16,
    utf16_to_index,
)


def test_cursor_inside_inline_formula() -> None:
    text = "a $x^2$ b"
    span = find_formula_at(text, text.index("^"))
    assert span == FormulaSpan(start=2, end=7, latex="x^2", display=False)


def test_cursor_on_the_edges_counts_as_inside() -> None:
    text = "a $x$ b"
    assert find_formula_at(text, 2) is not None  # just before the opening $
    assert find_formula_at(text, 5) is not None  # just after the closing $
    assert find_formula_at(text, 1) is None
    assert find_formula_at(text, 6) is None


def test_cursor_in_plain_text_is_not_in_a_formula() -> None:
    assert find_formula_at("just text", 4) is None
    assert find_formula_at("", 0) is None


def test_display_formula_may_span_lines() -> None:
    text = "intro\n\n$$\n\\frac{a}{b}\n= c\n$$\n\nend"
    span = find_formula_at(text, text.index("frac"))
    assert span is not None
    assert span.display
    assert span.latex == "\\frac{a}{b}\n= c"


def test_two_formulas_on_one_line_pick_the_one_under_the_cursor() -> None:
    text = "$a$ and $b$"
    assert find_formula_at(text, 1).latex == "a"  # type: ignore[union-attr]
    assert find_formula_at(text, 9).latex == "b"  # type: ignore[union-attr]


@pytest.mark.parametrize(
    "text",
    [
        "it costs $5 and $6 today",  # prices are not math
        "$ spaced $",  # delimiters next to spaces
        "\\$x\\$ is escaped",  # escaped dollar signs
        "`$x$` inside code",
        "```\n$x$\n```",
        "$$$$",
        "$$ $$",
    ],
)
def test_text_that_is_not_math(text: str) -> None:
    assert all(find_formula_at(text, index) is None for index in range(len(text) + 1))


def test_inline_formula_does_not_cross_a_blank_line() -> None:
    text = "$a\n\nb$"
    assert all(find_formula_at(text, index) is None for index in range(len(text) + 1))


@pytest.mark.parametrize("position", [-1, 99])
def test_position_out_of_range(position: int) -> None:
    assert find_formula_at("$x$", position) is None


def test_qt_positions_match_python_indexes_in_plain_text() -> None:
    assert utf16_to_index("abc $x$", 5) == 5


def test_qt_positions_after_an_emoji_are_one_unit_further() -> None:
    text = "😀 $x$"  # the emoji is 2 UTF-16 units in Qt, 1 character in Python
    qt_position_inside_formula = 4  # after "😀 $" in Qt
    index = utf16_to_index(text, qt_position_inside_formula)
    assert index == 3
    assert find_formula_at(text, index) is not None


def test_index_to_utf16_is_the_inverse_of_utf16_to_index() -> None:
    text = "😀 a 😀 $x$"
    for index in range(len(text) + 1):
        assert utf16_to_index(text, index_to_utf16(text, index)) == index


def test_index_to_utf16_counts_an_emoji_as_two_units() -> None:
    assert index_to_utf16("😀x", 1) == 2
    assert index_to_utf16("abc", 2) == 2


def test_dollar_signs_inside_apostrophe_code_are_not_math() -> None:
    from mathix.math.latex.cursor import find_formula_at

    assert find_formula_at("use '$x$' here", 7) is None
    assert find_formula_at("'''\n$x$\n'''", 5) is None
    assert find_formula_at("a $x$ b", 3) is not None
