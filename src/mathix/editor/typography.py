# SPDX-License-Identifier: GPL-3.0-only
"""How big the Markdown titles are drawn (no Qt).

``# `` and ``## `` titles are shown in a larger font. The sizes are factors of the normal text
size and can be changed in the appearance file (see ``ui/themes/appearance.py``).
"""

from __future__ import annotations

DEFAULT_TITLE_SCALES = {"h1": 1.9, "h2": 1.45}
TITLE_SCALE_LIMITS = (1.0, 3.0)  # smallest and largest factor accepted

_scales = dict(DEFAULT_TITLE_SCALES)


def set_title_scales(h1: float, h2: float) -> None:
    """Use these factors (times the text size) for ``#`` and ``##`` titles."""
    _scales["h1"], _scales["h2"] = h1, h2


def title_scales() -> dict[str, float]:
    """A copy of the factors in use: ``{"h1": ..., "h2": ...}``."""
    return dict(_scales)
