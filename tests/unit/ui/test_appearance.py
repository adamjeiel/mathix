# SPDX-License-Identifier: GPL-3.0-only
"""The appearance file: defaults, overrides, wrong values and the generated template."""

from __future__ import annotations

import tomllib
from dataclasses import fields
from pathlib import Path

from mathix.editor.palette import GRUVBOX_DARK, GRUVBOX_LIGHT, EditorPalette
from mathix.ui.themes.appearance import (
    PALETTE_HELP,
    TOKEN_HELP,
    Appearance,
    appearance_from_dict,
    default_appearance_text,
    ensure_appearance_file,
    load_appearance,
)
from mathix.ui.themes.tokens import GRUVBOX_DARK_TOKENS, GRUVBOX_LIGHT_TOKENS, Tokens


def test_every_color_and_size_is_documented_in_the_template() -> None:
    assert {f.name for f in fields(Tokens)} == set(TOKEN_HELP)
    assert {f.name for f in fields(EditorPalette)} == set(PALETTE_HELP)


def test_the_template_is_valid_and_changes_nothing() -> None:
    parsed = tomllib.loads(default_appearance_text())
    appearance = appearance_from_dict(parsed)
    assert appearance.warnings == ()
    assert appearance == Appearance()
    assert appearance.dark_tokens == GRUVBOX_DARK_TOKENS
    assert appearance.light_palette == GRUVBOX_LIGHT


def test_values_are_overridden_and_the_rest_keeps_its_default() -> None:
    appearance = appearance_from_dict(
        {
            "dark": {
                "interface": {"accent": "#ff0000", "radius": 12},
                "editor": {"heading": "#00ff00"},
            },
            "titles": {"h1_scale": 2.2},
            "fonts": {"interface": "Inter", "serif": ["Georgia"]},
        }
    )
    assert appearance.warnings == ()
    assert appearance.dark_tokens.accent == "#ff0000"
    assert appearance.dark_tokens.radius == 12
    assert appearance.dark_tokens.canvas == GRUVBOX_DARK_TOKENS.canvas
    assert appearance.dark_palette.heading == "#00ff00"
    assert appearance.light_tokens == GRUVBOX_LIGHT_TOKENS
    assert (appearance.title_h1, appearance.title_h2) == (2.2, 1.45)
    assert appearance.interface_font == "Inter"
    assert appearance.serif_fonts == ("Georgia",)


def test_wrong_values_are_ignored_with_a_warning() -> None:
    appearance = appearance_from_dict(
        {
            "dark": {
                "interface": {"accent": "vermelho", "radius": -3, "nope": "#fff", "text": 5},
                "editor": {"heading": "rgba(1, 2, 3, 0.5)"},  # not allowed in the editor
                "other": {},
            },
            "titles": {"h1_scale": 99, "h3_scale": 1},
            "fonts": {"serif": []},
            "mystery": 1,
        }
    )
    assert appearance.dark_tokens == GRUVBOX_DARK_TOKENS
    assert appearance.dark_palette == GRUVBOX_DARK
    assert appearance.title_h1 == 1.9
    assert len(appearance.warnings) == 10


def test_rgba_is_accepted_where_the_style_sheet_takes_it() -> None:
    appearance = appearance_from_dict(
        {"light": {"interface": {"select_bg": "rgba(10, 20, 30, 0.5)", "canvas": "rgb(1,2,3)"}}}
    )
    assert appearance.light_tokens.select_bg == "rgba(10, 20, 30, 0.5)"
    assert appearance.light_tokens.canvas == GRUVBOX_LIGHT_TOKENS.canvas
    assert len(appearance.warnings) == 1


def test_a_missing_or_broken_file_never_stops_the_app(tmp_path: Path) -> None:
    assert load_appearance(tmp_path / "nada.toml") == Appearance()
    broken = tmp_path / "appearance.toml"
    broken.write_text("[dark\naccent = ", encoding="utf-8")
    result = load_appearance(broken)
    assert result.dark_tokens == GRUVBOX_DARK_TOKENS
    assert len(result.warnings) == 1
    broken.write_bytes(b"\xff\xfe\x00")
    assert len(load_appearance(broken).warnings) == 1


def test_the_file_is_created_once_and_never_overwritten(tmp_path: Path) -> None:
    path = tmp_path / "config" / "appearance.toml"
    assert ensure_appearance_file(path) == path
    assert path.read_text(encoding="utf-8") == default_appearance_text()
    path.write_text("[titles]\nh1_scale = 2.5\n", encoding="utf-8")
    ensure_appearance_file(path)
    assert load_appearance(path).title_h1 == 2.5
