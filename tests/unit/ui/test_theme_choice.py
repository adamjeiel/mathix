# SPDX-License-Identifier: GPL-3.0-only
"""Light theme, the theme setting and "follow the system" (no Qt needed)."""

from __future__ import annotations

import re

import pytest

from mathix.editor.palette import GRUVBOX_DARK, GRUVBOX_LIGHT, palette_for
from mathix.platform.settings import CHOICES, Settings, settings_from_dict
from mathix.ui.themes.resolve import DARK, LIGHT, SYSTEM, resolve_theme
from mathix.ui.themes.stylesheet import build_stylesheet
from mathix.ui.themes.tokens import (
    GRUVBOX_DARK_TOKENS,
    GRUVBOX_LIGHT_TOKENS,
    Tokens,
    tokens_for,
)

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_COLOR_FIELDS = (
    "chrome",
    "panel",
    "canvas",
    "raised",
    "raised_hover",
    "border",
    "text",
    "text_strong",
    "text_muted",
    "accent",
    "on_accent",
    "title",
    "folder",
    "select_fg",
    "success",
    "danger",
)


def _luminance(hex_color: str) -> float:
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(foreground: str, background: str) -> float:
    lighter, darker = sorted((_luminance(foreground), _luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


# --- choosing the theme ------------------------------------------------------------


@pytest.mark.parametrize(
    ("setting", "system_is_dark", "expected"),
    [
        (DARK, False, DARK),
        (DARK, True, DARK),
        (DARK, None, DARK),
        (LIGHT, True, LIGHT),
        (LIGHT, False, LIGHT),
        (LIGHT, None, LIGHT),
        (SYSTEM, True, DARK),
        (SYSTEM, False, LIGHT),
        (SYSTEM, None, DARK),  # the desktop does not say: keep the app's original look
    ],
)
def test_resolve_theme(setting: str, system_is_dark: bool | None, expected: str) -> None:
    assert resolve_theme(setting, system_is_dark) == expected


def test_an_unknown_setting_behaves_like_system() -> None:
    assert resolve_theme("blue", True) == DARK
    assert resolve_theme("blue", False) == LIGHT


def test_each_resolved_theme_has_tokens_and_an_editor_palette() -> None:
    assert tokens_for(DARK) is GRUVBOX_DARK_TOKENS
    assert tokens_for(LIGHT) is GRUVBOX_LIGHT_TOKENS
    assert palette_for(DARK) is GRUVBOX_DARK
    assert palette_for(LIGHT) is GRUVBOX_LIGHT


# --- the setting ---------------------------------------------------------------------


def test_the_theme_setting_defaults_to_following_the_system() -> None:
    assert Settings().theme == SYSTEM
    assert set(CHOICES["theme"]) == {SYSTEM, DARK, LIGHT}


@pytest.mark.parametrize("value", [DARK, LIGHT, SYSTEM])
def test_valid_theme_values_are_kept(value: str) -> None:
    assert settings_from_dict({"theme": value}).theme == value


@pytest.mark.parametrize("bad", ["blue", "", 3, None, ["dark"]])
def test_invalid_theme_values_fall_back_to_the_default(bad: object) -> None:
    assert settings_from_dict({"theme": bad}).theme == SYSTEM


# --- the light colors ------------------------------------------------------------------


def test_light_tokens_are_valid_colors() -> None:
    for name in _COLOR_FIELDS:
        assert _HEX.match(getattr(GRUVBOX_LIGHT_TOKENS, name)), name
    assert isinstance(GRUVBOX_LIGHT_TOKENS, Tokens)


def test_light_surfaces_are_light_and_the_text_is_dark() -> None:
    t = GRUVBOX_LIGHT_TOKENS
    for surface in (t.chrome, t.panel, t.canvas):
        assert _luminance(surface) > 0.5, surface
    assert _luminance(t.text) < 0.1
    # Same depth order as the dark theme: the page is the lightest, the frame darker.
    assert _luminance(t.chrome) < _luminance(t.panel) < _luminance(t.canvas)
    assert _luminance(t.raised_hover) < _luminance(t.raised) < _luminance(t.canvas)


def test_light_text_is_readable_on_every_surface() -> None:
    t = GRUVBOX_LIGHT_TOKENS
    for surface in (t.chrome, t.panel, t.canvas, t.raised):
        assert contrast(t.text, surface) >= 4.5, surface
        assert contrast(t.text_strong, surface) >= 4.5, surface
    for surface in (t.chrome, t.panel):
        assert contrast(t.text_muted, surface) >= 4.5, surface


def test_light_accent_and_status_colors_are_readable() -> None:
    t = GRUVBOX_LIGHT_TOKENS
    assert contrast(t.on_accent, t.accent) >= 4.5
    assert contrast(t.on_accent, t.text_strong) >= 4.5  # primary button on hover
    for color in (t.success, t.danger, t.accent):
        assert contrast(color, t.chrome) >= 4.5, color
    assert contrast(t.accent, t.canvas) >= 3.0


def test_the_light_style_sheet_is_complete_and_uses_only_light_tokens() -> None:
    qss = build_stylesheet(GRUVBOX_LIGHT_TOKENS)
    assert qss.count("{") == qss.count("}")
    assert "{t." not in qss
    allowed = {getattr(GRUVBOX_LIGHT_TOKENS, n).lower() for n in _COLOR_FIELDS}
    allowed.add(GRUVBOX_LIGHT_TOKENS.select_bg.lower())
    for color in re.findall(r"#[0-9a-fA-F]{6}\b", qss):
        assert color.lower() in allowed
    assert GRUVBOX_DARK_TOKENS.panel not in qss  # nothing left over from the dark theme


def test_light_editor_colors_are_readable() -> None:
    p = GRUVBOX_LIGHT
    for name in (
        "text",
        "heading",
        "bold",
        "italic",
        "link",
        "external_link",
        "image",
        "list_marker",
    ):
        assert contrast(getattr(p, name), p.background) >= 4.5, name
    for name in ("marker", "quote", "line_numbers"):
        assert contrast(getattr(p, name), p.background) >= 3.0, name
    assert contrast(p.math, p.math_bg) >= 4.5
    assert contrast(p.code, p.code_bg) >= 4.5
    assert 1.02 < contrast(p.grid, p.background) < 1.25  # a faint texture, as in the dark theme
    assert _luminance(p.background) > 0.5


def test_the_two_editor_palettes_differ_in_every_background() -> None:
    assert GRUVBOX_LIGHT.background != GRUVBOX_DARK.background
    assert GRUVBOX_LIGHT.selection != GRUVBOX_DARK.selection


# --- the second light palette: contrast, color and the red titles ------------------------


def test_light_sidebar_is_clearly_darker_than_the_page() -> None:
    t = GRUVBOX_LIGHT_TOKENS
    assert contrast(t.canvas, t.chrome) >= 1.25
    assert contrast(t.canvas, t.border) >= 1.5


def test_selected_rows_and_titles_are_readable_in_both_themes() -> None:
    light = GRUVBOX_LIGHT_TOKENS
    assert contrast(light.select_fg, light.select_bg) >= 4.5  # opaque pill in the light theme
    for color in (light.title, light.folder):
        assert contrast(color, light.chrome) >= 4.5, color
        assert contrast(color, light.canvas) >= 4.5, color
    dark = GRUVBOX_DARK_TOKENS
    for color in (dark.title, dark.folder, dark.select_fg):
        assert contrast(color, dark.chrome) >= 4.5, color


def test_light_markdown_titles_are_red() -> None:
    heading = GRUVBOX_LIGHT.heading
    red, green, blue = (int(heading[i : i + 2], 16) for i in (1, 3, 5))
    assert red > 2 * green and red > 2 * blue  # a red, not the old brown-yellow
    assert contrast(heading, GRUVBOX_LIGHT.background) >= 4.5


def test_both_palettes_have_paper_lines_that_stay_faint() -> None:
    for p in (GRUVBOX_DARK, GRUVBOX_LIGHT):
        assert _HEX.match(p.rule) and _HEX.match(p.margin)
        assert 1.02 < contrast(p.rule, p.background) < 1.6
        assert 1.3 < contrast(p.margin, p.background) < 3.5  # the margin is easy to see


def test_the_style_sheet_sets_titles_in_the_given_serif_family() -> None:
    qss = build_stylesheet(GRUVBOX_LIGHT_TOKENS, "Source Serif 4")
    assert "font-family: 'Source Serif 4'" in qss
    assert "#settingsPageTitle" in qss and "#statusPath" in qss
