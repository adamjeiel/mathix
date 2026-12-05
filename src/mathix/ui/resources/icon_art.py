# SPDX-License-Identifier: GPL-3.0-only
"""The drawings of Mathix's icons, as SVG text (no Qt, so tests can check them).

Every icon is drawn here from simple lines on a 24 x 24 grid, so no third-party icon
set (and no license to track) is needed. ``icons.py`` turns this text into Qt icons.
"""

from __future__ import annotations

# Shapes only; the color and stroke are added by ``icon_svg``.
_SHAPES: dict[str, str] = {
    # An open folder: the library.
    "library": (
        '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'
    ),
    # A page with a folded corner and two lines: a note.
    "note": (
        '<path d="M7 3h7l5 5v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/>'
        '<path d="M14 3v5h5M9 13h6M9 17h6"/>'
    ),
    # Two sliders: settings.
    "settings": (
        '<path d="M4 7h8M18 7h2M4 17h2M12 17h8"/>'
        '<circle cx="15" cy="7" r="2.5"/><circle cx="9" cy="17" r="2.5"/>'
    ),
    # The sum sign: math symbols.
    "symbols": '<path d="M18 5H7l6 7-6 7h11"/>',
}

ICON_NAMES = tuple(_SHAPES)

_STROKE_WIDTH = 1.8


def icon_svg(name: str, color: str) -> str:
    """Return the SVG text of icon ``name`` drawn with lines of ``color``."""
    try:
        shapes = _SHAPES[name]
    except KeyError:
        raise ValueError(f"Unknown icon {name!r}; choose one of {', '.join(ICON_NAMES)}") from None
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{_STROKE_WIDTH}" '
        f'stroke-linecap="round" stroke-linejoin="round">{shapes}</svg>'
    )


def app_icon_svg(background: str, foreground: str) -> str:
    """The application icon: a sum sign on a rounded square."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'
        f'<rect width="64" height="64" rx="14" fill="{background}"/>'
        f'<path d="M45 16H20l15 16-15 16h25" fill="none" stroke="{foreground}" '
        'stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )
