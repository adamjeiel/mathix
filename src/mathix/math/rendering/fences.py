# SPDX-License-Identifier: GPL-3.0-only
"""Shapes of the brackets drawn around matrices and ``cases``.

Pure geometry, no matplotlib: each function returns polylines (lists of ``(x, y)``
points, y pointing up, in pixels) that the renderer strokes with round line ends.
"""

from __future__ import annotations

import math

from mathix.math.rendering.grid import Fence

Point = tuple[float, float]
Polyline = list[Point]

_STEPS = 16  # points per curve: enough to look smooth at any size we draw

# Width of each fence, as a fraction of the font size ("em").
_WIDTH_EM = {
    Fence.NONE: 0.0,
    Fence.PAREN: 0.35,
    Fence.BRACKET: 0.3,
    Fence.BRACE: 0.55,
    Fence.BAR: 0.2,
    Fence.DOUBLE_BAR: 0.4,
    Fence.LEFT_BRACE: 0.55,
}


def fence_width(fence: Fence, em: float) -> float:
    """Horizontal room, in pixels, that one side of ``fence`` takes."""
    return _WIDTH_EM[fence] * em


def has_left(fence: Fence) -> bool:
    return fence is not Fence.NONE


def has_right(fence: Fence) -> bool:
    return fence not in (Fence.NONE, Fence.LEFT_BRACE)


def left_fence(fence: Fence, x: float, bottom: float, top: float, width: float) -> list[Polyline]:
    """Polylines of the opening side, inside the box ``[x, x + width] x [bottom, top]``."""
    if fence is Fence.PAREN:
        return [_paren(x, bottom, top, width)]
    if fence is Fence.BRACKET:
        return [[(x + width, top), (x, top), (x, bottom), (x + width, bottom)]]
    if fence is Fence.BAR:
        middle = x + width / 2
        return [[(middle, top), (middle, bottom)]]
    if fence is Fence.DOUBLE_BAR:
        return [[(x + width * f, top), (x + width * f, bottom)] for f in (0.25, 0.75)]
    if fence in (Fence.BRACE, Fence.LEFT_BRACE):
        return [_brace(x, bottom, top, width)]
    return []


def right_fence(fence: Fence, x: float, bottom: float, top: float, width: float) -> list[Polyline]:
    """Polylines of the closing side: the opening side mirrored left to right."""
    return [
        [(2 * x + width - px, py) for px, py in line]
        for line in left_fence(fence, x, bottom, top, width)
    ]


def _paren(x: float, bottom: float, top: float, width: float) -> Polyline:
    middle = (top + bottom) / 2
    half = (top - bottom) / 2
    points = []
    for step in range(_STEPS * 2 + 1):
        t = step / _STEPS - 1  # -1 .. 1
        points.append((x + width * t * t, middle + t * half))
    return points


def _brace(x: float, bottom: float, top: float, width: float) -> Polyline:
    """A curly brace: two quarter circles at each end and a pointed middle."""
    middle = (top + bottom) / 2
    radius = min(width / 2, (top - bottom) / 4)
    right = x + width
    stem = right - radius  # x of the vertical stem
    cusp = stem - radius  # x of the tip that points left

    upper: Polyline = []
    for step in range(_STEPS + 1):  # from the top end curving down into the stem
        angle = math.pi / 2 + (math.pi / 2) * step / _STEPS
        upper.append((right + radius * math.cos(angle), top - radius + radius * math.sin(angle)))
    for step in range(_STEPS + 1):  # from the stem curving left into the tip
        angle = -(math.pi / 2) * step / _STEPS
        upper.append((cusp + radius * math.cos(angle), middle + radius + radius * math.sin(angle)))
    lower = [(px, 2 * middle - py) for px, py in reversed(upper)]
    return upper + lower
