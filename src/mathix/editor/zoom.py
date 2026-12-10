# SPDX-License-Identifier: GPL-3.0-only
"""Editor zoom arithmetic (no Qt): Ctrl+wheel changes the size, Ctrl+0 returns to the setting."""

from __future__ import annotations

MIN_SIZE = 8
MAX_SIZE = 32


def zoomed(size: int, steps: int) -> int:
    """``size`` moved by ``steps`` points, kept between ``MIN_SIZE`` and ``MAX_SIZE``."""
    return max(MIN_SIZE, min(MAX_SIZE, size + steps))
