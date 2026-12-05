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
    success="#b8bb26",
    danger="#fc5c49",
    radius=8,
    radius_small=6,
)
