# SPDX-License-Identifier: GPL-3.0-only
"""Which theme to show: the user's choice, or the desktop's when they ask to follow it.

No Qt here, so every case can be tested. The Qt side (``manager.py``) only has to read the
desktop's preference and pass it in.
"""

from __future__ import annotations

SYSTEM = "system"
DARK = "dark"
LIGHT = "light"
THEME_CHOICES = (SYSTEM, DARK, LIGHT)


def resolve_theme(setting: str, system_is_dark: bool | None) -> str:
    """``"dark"`` or ``"light"`` for a setting (``"system"``, ``"dark"`` or ``"light"``).

    Args:
        setting: the user's choice. Anything unknown behaves like ``"system"``.
        system_is_dark: what the desktop prefers; ``None`` when it does not say, in which
            case the original dark look is kept.
    """
    if setting == DARK:
        return DARK
    if setting == LIGHT:
        return LIGHT
    if system_is_dark is None:
        return DARK
    return DARK if system_is_dark else LIGHT
