# SPDX-License-Identifier: GPL-3.0-only
"""Editor zoom limits (no Qt)."""

from __future__ import annotations

import pytest

from mathix.editor.zoom import MAX_SIZE, MIN_SIZE, zoomed


@pytest.mark.parametrize(
    ("size", "steps", "expected"),
    [
        (11, 1, 12),
        (11, -1, 10),
        (MIN_SIZE, -1, MIN_SIZE),
        (MAX_SIZE, 1, MAX_SIZE),
        (11, 100, MAX_SIZE),
    ],
)
def test_zoom_stays_between_the_limits(size: int, steps: int, expected: int) -> None:
    assert zoomed(size, steps) == expected
