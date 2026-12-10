# SPDX-License-Identifier: GPL-3.0-only
"""Things drawn on demand must use the theme on screen (no Qt needed)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from mathix.editor.palette import GRUVBOX_DARK, GRUVBOX_LIGHT
from mathix.ui.themes.active import active_theme_name, active_tokens, set_active_theme
from mathix.ui.themes.tokens import GRUVBOX_DARK_TOKENS, GRUVBOX_LIGHT_TOKENS
from mathix.ui.widgets.cheatsheet_html import cheatsheet_html
from mathix.ui.widgets.status_text import SaveState, save_badge


@pytest.fixture(autouse=True)
def _back_to_dark() -> Iterator[None]:
    yield
    set_active_theme("dark")


def test_the_active_theme_starts_dark_and_can_change() -> None:
    assert active_theme_name() == "dark"
    assert active_tokens() is GRUVBOX_DARK_TOKENS
    set_active_theme("light")
    assert active_theme_name() == "light"
    assert active_tokens() is GRUVBOX_LIGHT_TOKENS


def test_an_unknown_theme_name_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown theme"):
        set_active_theme("purple")
    assert active_theme_name() == "dark"


def test_the_save_badge_follows_the_active_theme() -> None:
    dark = save_badge(SaveState.SAVED)
    assert GRUVBOX_DARK_TOKENS.success in dark
    set_active_theme("light")
    light = save_badge(SaveState.SAVED)
    assert GRUVBOX_LIGHT_TOKENS.success in light
    assert GRUVBOX_DARK_TOKENS.success not in light


def test_the_cheat_sheet_follows_the_active_theme() -> None:
    dark = cheatsheet_html()
    assert GRUVBOX_DARK.math in dark
    assert GRUVBOX_DARK_TOKENS.title in dark
    set_active_theme("light")
    light = cheatsheet_html()
    assert GRUVBOX_LIGHT.math in light
    assert GRUVBOX_LIGHT_TOKENS.title in light
    assert GRUVBOX_DARK.math_bg not in light
