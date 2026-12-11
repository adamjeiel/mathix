# SPDX-License-Identifier: GPL-3.0-only
"""Colors used by the Markdown editor.

Kept in one place, without Qt, so a theme (dark, light, ...) is just another
``EditorPalette`` value and the colors can be checked by tests (see
tests/unit/editor/test_palette.py, which verifies the text is readable).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EditorPalette:
    """Every color the editor and its Markdown highlighting use (hex strings)."""

    background: str
    text: str
    selection: str
    grid: str
    rule: str  # horizontal lines of the ruled paper (grid off)
    margin: str  # the vertical margin line on the left, like a paper notebook
    gutter: str
    line_numbers: str
    heading: str
    bold: str
    italic: str
    marker: str
    list_marker: str
    quote: str
    link: str
    external_link: str
    image: str  # ![](picture.png)
    math: str
    math_bg: str
    code: str
    code_bg: str


# Dark Gruvbox. "background" and "text" are the project colors chosen by the
# owner (black #3c3836, accent #ebdbb2). The grid is only a few steps lighter
# than the background so it stays a faint texture and never competes with text.
GRUVBOX_DARK = EditorPalette(
    background="#3c3836",
    text="#ebdbb2",
    selection="#665c54",
    grid="#45403d",
    rule="#4d4743",
    margin="#8d473e",
    gutter="#32302f",
    line_numbers="#a89984",
    heading="#fabd2f",
    bold="#fbf1c7",
    italic="#d5c4a1",
    marker="#a89984",
    list_marker="#fe8019",
    quote="#a89984",
    link="#8ec07c",
    external_link="#8fb0c2",
    image="#e3a1b4",
    math="#fe8019",
    math_bg="#32302f",
    code="#b8bb26",
    code_bg="#2b2928",
)


# Light Gruvbox: cream page, dark brown text, faded accent colors that keep a contrast of
# at least 4.5 on the page (checked by tests/unit/ui/test_theme_choice.py).
GRUVBOX_LIGHT = EditorPalette(
    background="#fbf1c7",
    text="#3c3836",
    selection="#d5c4a1",
    grid="#efe3b4",
    rule="#e1d19b",
    margin="#d18570",
    gutter="#e3d2a0",
    line_numbers="#6f6354",
    heading="#9d0006",
    bold="#282828",
    italic="#504945",
    marker="#7c6f64",
    list_marker="#af3a03",
    quote="#6e6256",
    link="#386a4a",
    external_link="#076678",
    image="#8f3f71",
    math="#af3a03",
    math_bg="#f2e5bc",
    code="#5c5b08",
    code_bg="#ecdfae",
)

_BY_NAME = {"dark": GRUVBOX_DARK, "light": GRUVBOX_LIGHT}


def set_palette_for(theme: str, palette: EditorPalette) -> None:
    """Replace the editor palette of a theme (the appearance file does this at start-up)."""
    if theme not in _BY_NAME:
        raise ValueError(f"unknown theme: {theme!r}")
    _BY_NAME[theme] = palette


def palette_for(theme: str) -> EditorPalette:
    """The editor palette of a resolved theme name (``"dark"`` or ``"light"``)."""
    return _BY_NAME[theme]
