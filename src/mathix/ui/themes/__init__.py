# SPDX-License-Identifier: GPL-3.0-only
"""Theme definitions for Mathix.

``tokens`` and ``stylesheet`` contain no Qt and can be imported anywhere (tests
included). ``GruvboxPalette`` and ``apply_gruvbox_theme`` need PySide6, so they are
loaded only when first asked for.
"""

from __future__ import annotations

from typing import Any

__all__ = ["GruvboxPalette", "apply_app_font", "apply_gruvbox_theme", "apply_theme_colors"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from mathix.ui.themes import gruvbox  # noqa: PLC0415 - lazy: this module needs Qt

        return getattr(gruvbox, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
