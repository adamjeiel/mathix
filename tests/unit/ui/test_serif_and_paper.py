# SPDX-License-Identifier: GPL-3.0-only
"""Serif font choice and the position of the notebook rules (no Qt)."""

from __future__ import annotations

import pytest

from mathix.editor.paper import rule_positions, uniform_rules
from mathix.ui.themes.active import serif_family, set_serif_family
from mathix.ui.themes.fonts import GENERIC_SERIF, pick_serif


def test_the_best_available_serif_is_chosen() -> None:
    assert pick_serif(["Arial", "DejaVu Serif", "Source Serif 4"]) == "Source Serif 4"
    assert pick_serif(["Arial", "Noto Serif", "Georgia"]) == "Noto Serif"


def test_case_does_not_matter_and_the_installed_spelling_is_returned() -> None:
    assert pick_serif(["source serif 4"]) == "source serif 4"


def test_without_any_known_serif_the_generic_one_is_used() -> None:
    assert pick_serif(["Arial", "Comic Sans"]) == GENERIC_SERIF
    assert pick_serif([]) == GENERIC_SERIF


def test_the_serif_family_is_remembered() -> None:
    set_serif_family("Noto Serif")
    assert serif_family() == "Noto Serif"
    set_serif_family("")
    assert serif_family() == "serif"


def test_rules_follow_each_text_line_then_continue_below_the_note() -> None:
    lines = [(0, 20), (20, 40), (60, 80)]
    assert rule_positions(lines, 20, 150) == [20, 40, 80, 100, 120, 140]


def test_a_title_two_rows_tall_gets_two_rules() -> None:
    assert rule_positions([(0, 20), (20, 60), (60, 80)], 20, 80) == [20, 40, 60, 80]


def test_a_slightly_off_title_still_splits_evenly() -> None:
    assert rule_positions([(0, 42)], 20, 42) == [21, 42]


def test_rules_never_pass_the_limit() -> None:
    assert rule_positions([(0, 20), (20, 40)], 20, 40) == [20, 40]
    assert rule_positions([(0, 20), (20, 40), (40, 60)], 20, 50) == [20, 40]


def test_an_empty_note_still_gets_rules() -> None:
    assert rule_positions([], 25, 80) == [25, 50, 75]


@pytest.mark.parametrize("pitch", [0, 0.5])
def test_a_tiny_pitch_cannot_loop_forever(pitch: float) -> None:
    assert rule_positions([(0, 10)], pitch, 100) == [10]


def test_uniform_rules_are_equally_spaced_and_cover_the_area() -> None:
    assert uniform_rules(22, 22, 1, 100) == [22, 44, 66, 88]
    assert uniform_rules(22, 22, 50, 100) == [66, 88]  # only what is on screen


def test_uniform_rules_continue_above_the_anchor() -> None:
    assert uniform_rules(100, 20, 1, 60) == [20, 40, 60]
