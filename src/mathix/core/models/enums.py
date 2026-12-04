# SPDX-License-Identifier: GPL-3.0-only
"""Enumerations shared by the domain models.
"""

from __future__ import annotations

from enum import Enum


class OrderingMode(Enum):
    """Supported ordering modes for folders and notes."""

    ALPHABETICAL = "alphabetical"
    LAST_MODIFIED = "last_modified"
    MANUAL = "manual"


class TagColor(Enum):
    """Predefined tag colors used for folder visual representation.

    Each color has a hex value for UI rendering. The special ``NONE`` value
    represents the absence of a color (default folder appearance).
    """

    NONE = "#000000"
    RED = "#E53935"
    ORANGE = "#FB8C00"
    YELLOW = "#FDD835"
    GREEN = "#43A047"
    TEAL = "#00897B"
    BLUE = "#1E88E5"
    INDIGO = "#3949AB"
    PURPLE = "#8E24AA"
    PINK = "#D81B60"

    @property
    def hex(self) -> str:
        """Return the hex color string."""
        return self.value
