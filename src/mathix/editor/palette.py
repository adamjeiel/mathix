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
    math="#fe8019",
    math_bg="#32302f",
    code="#b8bb26",
    code_bg="#32302f",
)
