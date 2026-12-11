# SPDX-License-Identifier: GPL-3.0-only
"""Design tokens: every color, radius and size the interface uses, in one place.

This file has no Qt in it, so the values can be checked by tests (for example that
text stays readable on every surface). The style sheet in ``stylesheet.py`` and the
icons are built only from these values; no other module should invent its own colors.

The look is "Gruvbox refined": three surface levels give depth (chrome < panel < canvas
< raised), and one amber accent marks what is selected, focused or primary.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Tokens:
    """Colors (hex strings) and sizes (pixels) of one theme."""

    # --- Surfaces, from the darkest to the lightest ---
    chrome: str  # status bar, sidebar, side panels: the "frame" around the page
    panel: str  # inputs, cards, menus
    canvas: str  # the writing surface and dialogs (the owner's chosen "black")
    raised: str  # buttons and hovered rows
    raised_hover: str  # pressed or strongly hovered controls
    border: str  # thin lines between areas

    # --- Text ---
    text: str
    text_strong: str  # titles and selected rows
    text_muted: str  # secondary labels, status bar

    # --- Accent (amber) ---
    accent: str  # focus ring, checked buttons, primary button
    accent_soft: str  # translucent amber for selected rows (a CSS rgba value)
    on_accent: str  # text that sits on top of ``accent``

    # --- Titles and selection ---
    title: str  # library name, panel titles, Settings page titles (set in a serif font)
    folder: str  # folder names in the file tree and Settings categories
    select_bg: str  # the selected row of a list or tree (a CSS color, may be rgba)
    select_fg: str  # text on ``select_bg``

    # --- Status colors ---
    success: str
    danger: str

    # --- Shapes ---
    radius: int
    radius_small: int


GRUVBOX_DARK_TOKENS = Tokens(
    chrome="#282828",
    panel="#32302f",
    canvas="#3c3836",
    raised="#504945",
    raised_hover="#665c54",
    border="#4a4541",
    text="#ebdbb2",
    text_strong="#fbf1c7",
    text_muted="#a89984",
    accent="#fabd2f",
    accent_soft="rgba(250, 189, 47, 0.18)",
    on_accent="#282828",
    title="#fabd2f",
    folder="#83a598",
    select_bg="rgba(250, 189, 47, 0.18)",
    select_fg="#fabd2f",
    success="#b8bb26",
    danger="#fc5c49",
    radius=8,
    radius_small=6,
)


# Gruvbox light: the same depth order (frame < side panels < page), with the page lightest.
# Colors come from the "faded" Gruvbox set so text stays readable on cream surfaces
# (tests/unit/ui/test_theme_choice.py checks every pair).
GRUVBOX_LIGHT_TOKENS = Tokens(
    chrome="#e6d6a6",  # sidebar, side panels and status bar: clearly darker than the page
    panel="#f2e5bc",
    canvas="#fbf1c7",
    raised="#d9c691",
    raised_hover="#cbb883",
    border="#bdae93",
    text="#3c3836",
    text_strong="#282828",
    text_muted="#5a5046",
    accent="#835208",
    accent_soft="rgba(131, 82, 8, 0.16)",
    on_accent="#fbf1c7",
    title="#9d3203",
    folder="#076678",
    select_bg="#9a5a0b",
    select_fg="#fbf1c7",
    success="#5f5c0a",
    danger="#9d0006",
    radius=8,
    radius_small=6,
)

_BY_NAME = {"dark": GRUVBOX_DARK_TOKENS, "light": GRUVBOX_LIGHT_TOKENS}


def set_tokens_for(theme: str, tokens: Tokens) -> None:
    """Replace the tokens of a theme (the appearance file does this at start-up)."""
    if theme not in _BY_NAME:
        raise ValueError(f"unknown theme: {theme!r}")
    _BY_NAME[theme] = tokens


def tokens_for(theme: str) -> Tokens:
    """The tokens of a resolved theme name (``"dark"`` or ``"light"``)."""
    return _BY_NAME[theme]
