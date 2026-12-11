# SPDX-License-Identifier: GPL-3.0-only
"""The theme that is on screen right now (no Qt).

Icons, the save badge and the cheat sheet are drawn when they are asked for, so they read
the colors from here instead of from a fixed dark theme. ``ThemeManager`` updates this when
the theme changes, then tells the windows to redraw.
"""

from __future__ import annotations

from mathix.ui.themes.resolve import DARK, LIGHT
from mathix.ui.themes.tokens import Tokens, tokens_for

_name = DARK
_serif = "serif"
_interface = "Helvetica"
_serif_preference: tuple[str, ...] = ()


def set_active_theme(name: str) -> None:
    """Remember the resolved theme name (``"dark"`` or ``"light"``)."""
    global _name  # noqa: PLW0603 - one theme is on screen at a time
    if name not in (DARK, LIGHT):
        raise ValueError(f"unknown theme: {name!r}")
    _name = name


def active_theme_name() -> str:
    """``"dark"`` or ``"light"``."""
    return _name


def active_tokens() -> Tokens:
    """Design tokens of the theme on screen."""
    return tokens_for(_name)


def set_serif_family(family: str) -> None:
    """Remember the serif family chosen at start-up (see ``themes/fonts.py``)."""
    global _serif  # noqa: PLW0603 - one font choice for the whole application
    _serif = family or "serif"


def set_interface_family(family: str) -> None:
    """Remember the font family of the interface (the appearance file can change it)."""
    global _interface  # noqa: PLW0603 - one font choice for the whole application
    _interface = family or "Helvetica"


def set_serif_preference(families: tuple[str, ...]) -> None:
    """Remember the serif families to try, best first (empty = the built-in list)."""
    global _serif_preference  # noqa: PLW0603 - one font choice for the whole application
    _serif_preference = families


def serif_preference() -> tuple[str, ...]:
    """The serif families the appearance file asked for (empty = use the built-in list)."""
    return _serif_preference


def interface_family() -> str:
    """The font family of the interface text."""
    return _interface


def serif_family() -> str:
    """The font family for titles."""
    return _serif
