# SPDX-License-Identifier: GPL-3.0-only
"""Highlighting rules that must agree with the formula finder (audit 5.6)."""

from __future__ import annotations

import pytest

from mathix.editor.markdown.highlighting import (
    IN_CODE_BLOCK,
    NORMAL,
    block_kind,
    scan_line,
    style_runs,
)
from mathix.math.latex.cursor import find_formula_at


def test_5_6_a_one_line_code_fence_does_not_open_a_block() -> None:
    spans, state = scan_line("```code```", NORMAL)
    assert state == NORMAL
    assert any(span.style == "code_inline" for span in spans)


def test_5_6_text_after_a_one_line_fence_is_not_swallowed() -> None:
    _, state = scan_line("```print(1)```", NORMAL)
    spans, state_after = scan_line("# Title", state)
    assert state_after == NORMAL
    assert spans[0].style == "h1"


def test_5_6_a_normal_opening_fence_still_opens() -> None:
    # With a language the state also carries it, so compare the kind of block.
    assert block_kind(scan_line("```python", NORMAL)[1]) == IN_CODE_BLOCK
    assert scan_line("```", NORMAL)[1] == IN_CODE_BLOCK
    assert scan_line("```", IN_CODE_BLOCK)[1] == NORMAL


@pytest.mark.parametrize(
    "line",
    [
        "$x+1$",
        "costs $5 and $10",
        r"escaped \$x\$ here",
        "$ x$ and $y $",
        "$$a+b$$",
        "mix $a$ and $$b$$ end",
        "`$x$` in code and $y$ outside",
        "$a$$b$",
        "a $x$5 b",
        "$$$x$$$",
    ],
)
def test_5_6_highlighting_and_the_formula_finder_agree_on_dollars(line: str) -> None:
    highlighted = {
        (span.start, span.start + span.length)
        for span in scan_line(line, NORMAL)[0]
        if span.style == "math_inline"
    }
    found = set()
    for position in range(len(line) + 1):
        formula = find_formula_at(line, position)
        if formula is not None:
            found.add((formula.start, formula.end))
    assert highlighted == found


def test_5_7_runs_merge_neighbouring_characters_with_the_same_styles() -> None:
    spans, _ = scan_line("a **bold** b", NORMAL)
    runs = style_runs(spans, len("a **bold** b"))
    # "a " | "**" | "bold" | "**" | " b"  -> far fewer pieces than 12 characters
    assert [(start, length) for start, length, _ in runs] == [(2, 2), (4, 4), (8, 2)]
    assert runs[0][2] == ("bold", "marker")
    assert runs[1][2] == ("bold",)


def test_5_7_a_line_without_styles_has_no_runs() -> None:
    assert style_runs([], 20) == []
    assert style_runs(scan_line("plain text", NORMAL)[0], 10) == []


def test_5_7_a_heading_is_one_run() -> None:
    spans, _ = scan_line("# Title", NORMAL)
    assert style_runs(spans, 7) == [(0, 7, ("h1",))]


def test_5_6_random_dollar_lines_never_disagree_with_the_formula_finder() -> None:
    import random

    rng = random.Random(1)
    alphabet = list("$$ \\x5a`")
    for _ in range(6000):
        line = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 9)))
        stripped = line.strip()
        if stripped.startswith("```") or (stripped.startswith("$$") and stripped.count("$$") == 1):
            continue  # fences and multi-line blocks are handled elsewhere
        highlighted = {
            (s.start, s.start + s.length)
            for s in scan_line(line, NORMAL)[0]
            if s.style == "math_inline"
        }
        found = set()
        for position in range(len(line) + 1):
            formula = find_formula_at(line, position)
            if formula is not None:
                found.add((formula.start, formula.end))
        assert highlighted == found, line
