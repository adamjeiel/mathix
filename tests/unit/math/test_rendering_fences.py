# SPDX-License-Identifier: GPL-3.0-only
"""Shapes of the brackets (pure geometry)."""

from __future__ import annotations

import pytest

from mathix.math.rendering.fences import fence_width, has_left, has_right, left_fence, right_fence
from mathix.math.rendering.grid import Fence

DRAWN = [f for f in Fence if f is not Fence.NONE]


def test_no_fence_draws_nothing() -> None:
    assert left_fence(Fence.NONE, 0, 0, 10, 5) == []
    assert fence_width(Fence.NONE, 20) == 0
    assert not has_left(Fence.NONE)
    assert not has_right(Fence.NONE)


def test_cases_has_only_a_left_brace() -> None:
    assert has_left(Fence.LEFT_BRACE)
    assert not has_right(Fence.LEFT_BRACE)


@pytest.mark.parametrize("fence", DRAWN)
def test_fence_stays_inside_its_box(fence: Fence) -> None:
    x, bottom, top, width = 10.0, 0.0, 80.0, 12.0
    for line in left_fence(fence, x, bottom, top, width):
        assert len(line) >= 2
        for px, py in line:
            assert x - 1e-9 <= px <= x + width + 1e-9
            assert bottom - 1e-9 <= py <= top + 1e-9


@pytest.mark.parametrize("fence", DRAWN)
def test_right_side_is_the_left_side_mirrored(fence: Fence) -> None:
    x, width = 10.0, 12.0
    left = left_fence(fence, x, 0, 80, width)
    right = right_fence(fence, x, 0, 80, width)
    for left_line, right_line in zip(left, right, strict=True):
        for (lx, ly), (rx, ry) in zip(left_line, right_line, strict=True):
            assert ly == ry
            assert lx + rx == pytest.approx(2 * x + width)
