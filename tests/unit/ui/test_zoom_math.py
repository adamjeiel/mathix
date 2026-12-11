# SPDX-License-Identifier: GPL-3.0-only
"""The image viewer's zoom arithmetic."""

from __future__ import annotations

from mathix.ui.widgets.zoom_math import MAX_ZOOM, MIN_ZOOM, fit_zoom, step_zoom


def test_a_big_image_is_reduced_to_fit_and_a_small_one_is_left_alone() -> None:
    assert fit_zoom(2000, 1000, 1000, 1000) == 0.5
    assert fit_zoom(1000, 4000, 1000, 1000) == 0.25
    assert fit_zoom(100, 100, 1000, 1000) == 1.0


def test_empty_sizes_do_not_crash() -> None:
    assert fit_zoom(0, 10, 100, 100) == 1.0
    assert fit_zoom(10, 10, 0, 0) == 1.0


def test_zoom_steps_are_symmetric_and_kept_in_range() -> None:
    assert abs(step_zoom(step_zoom(1.0, 1), -1) - 1.0) < 1e-9
    assert step_zoom(1.0, 100) == MAX_ZOOM
    assert step_zoom(1.0, -100) == MIN_ZOOM
