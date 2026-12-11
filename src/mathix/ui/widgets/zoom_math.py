# SPDX-License-Identifier: GPL-3.0-only
"""The arithmetic of the image viewer's zoom (no Qt, so it is tested with plain numbers)."""

from __future__ import annotations

MIN_ZOOM = 0.05
MAX_ZOOM = 8.0
ZOOM_STEP = 1.25  # each "+" or "-" multiplies or divides the size by this


def fit_zoom(image_w: int, image_h: int, view_w: int, view_h: int) -> float:
    """The zoom that makes the whole image fit the view; never above 100% (no enlarging)."""
    if image_w <= 0 or image_h <= 0 or view_w <= 0 or view_h <= 0:
        return 1.0
    return max(MIN_ZOOM, min(1.0, view_w / image_w, view_h / image_h))


def step_zoom(zoom: float, steps: int) -> float:
    """``zoom`` after ``steps`` presses of "+" (positive) or "-" (negative), kept in range."""
    return max(MIN_ZOOM, min(MAX_ZOOM, zoom * ZOOM_STEP**steps))
