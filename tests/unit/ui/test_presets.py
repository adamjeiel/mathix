# SPDX-License-Identifier: GPL-3.0-only
"""The ready-made color schemes: every file is valid and complete, and applying one is safe."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from mathix.ui.themes.appearance import Appearance, appearance_from_dict, default_appearance_text
from mathix.ui.themes.presets import (
    DEFAULT_PRESET,
    PRESETS,
    apply_preset,
    backup_path,
    current_preset_id,
    preset_by_id,
    preset_text,
)

ROOT = Path(__file__).resolve().parents[3]
IDS = [preset.id for preset in PRESETS]


def _luminance(color: str) -> float:
    color = color.lstrip("#")
    red, green, blue = (int(color[i : i + 2], 16) / 255 for i in (0, 2, 4))

    def channel(value: float) -> float:
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(red) + 0.7152 * channel(green) + 0.0722 * channel(blue)


def _contrast(first: str, second: str) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_ids_and_names_are_unique() -> None:
    assert len(set(IDS)) == len(IDS)
    assert len({preset.name for preset in PRESETS}) == len(PRESETS)
    assert DEFAULT_PRESET in IDS


@pytest.mark.parametrize("preset_id", IDS)
def test_every_scheme_is_valid_and_sets_every_value(preset_id: str) -> None:
    parsed = tomllib.loads(preset_text(preset_id))
    assert appearance_from_dict(parsed).warnings == ()
    template = tomllib.loads(default_appearance_text())
    for theme in ("dark", "light"):
        for section in ("interface", "editor"):
            assert set(parsed[theme][section]) == set(template[theme][section]), (theme, section)
    assert set(parsed["fonts"]) == set(template["fonts"])
    assert set(parsed["titles"]) == set(template["titles"])


@pytest.mark.parametrize("preset_id", IDS)
def test_the_main_text_is_readable_in_both_themes(preset_id: str) -> None:
    look = appearance_from_dict(tomllib.loads(preset_text(preset_id)))
    for tokens, palette in (
        (look.dark_tokens, look.dark_palette),
        (look.light_tokens, look.light_palette),
    ):
        assert _contrast(tokens.text, tokens.canvas) >= 4.5
        assert _contrast(tokens.text, tokens.panel) >= 4.5
        assert _contrast(palette.text, palette.background) >= 4.5


def test_the_default_scheme_is_what_mathix_generates() -> None:
    assert appearance_from_dict(tomllib.loads(preset_text(DEFAULT_PRESET))) == Appearance()


def test_the_other_schemes_really_look_different() -> None:
    default = Appearance()
    for preset in PRESETS:
        if preset.id != DEFAULT_PRESET:
            look = appearance_from_dict(tomllib.loads(preset_text(preset.id)))
            assert look.dark_tokens != default.dark_tokens, preset.id
            assert look.light_palette != default.light_palette, preset.id


def test_an_unknown_scheme_is_refused(tmp_path: Path) -> None:
    with pytest.raises(KeyError):
        preset_by_id("nope")
    with pytest.raises(KeyError):
        apply_preset("nope", tmp_path / "appearance.toml")
    assert not (tmp_path / "appearance.toml").exists()


def test_a_missing_file_counts_as_the_default(tmp_path: Path) -> None:
    assert current_preset_id(tmp_path / "appearance.toml") == DEFAULT_PRESET


@pytest.mark.parametrize("preset_id", IDS)
def test_applying_a_scheme_is_recognised_afterwards(preset_id: str, tmp_path: Path) -> None:
    path = tmp_path / "appearance.toml"
    assert apply_preset(preset_id, path) == path
    assert path.read_text(encoding="utf-8") == preset_text(preset_id)
    assert current_preset_id(path) == preset_id


def test_comments_and_spacing_do_not_change_which_scheme_it_is(tmp_path: Path) -> None:
    path = tmp_path / "appearance.toml"
    path.write_text("# my notes\n\n" + preset_text("e-ink").replace(" = ", "="), encoding="utf-8")
    assert current_preset_id(path) == "e-ink"


def test_a_changed_color_or_a_broken_file_is_the_users_own(tmp_path: Path) -> None:
    path = tmp_path / "appearance.toml"
    path.write_text(preset_text("catppuccin").replace("#1e1e2e", "#101010", 1), encoding="utf-8")
    assert current_preset_id(path) is None
    path.write_text("this is [not toml", encoding="utf-8")
    assert current_preset_id(path) is None


def test_the_old_file_is_kept_when_a_scheme_replaces_it(tmp_path: Path) -> None:
    path = tmp_path / "appearance.toml"
    path.write_text("[titles]\nh1_scale = 2.2\n", encoding="utf-8")
    apply_preset("gran-turismo", path)
    assert backup_path(path).name == "appearance.toml.bak"
    assert backup_path(path).read_text(encoding="utf-8") == "[titles]\nh1_scale = 2.2\n"
    assert current_preset_id(path) == "gran-turismo"


def test_no_backup_is_made_when_there_was_no_file(tmp_path: Path) -> None:
    path = tmp_path / "config" / "appearance.toml"
    apply_preset("e-ink", path)
    assert path.is_file()
    assert not backup_path(path).exists()


def test_the_scheme_files_are_listed_as_data_files() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "ui/resources/themes/*.toml" in pyproject["tool"]["setuptools"]["package-data"]["mathix"]
    shipped = {p.stem for p in (ROOT / "src/mathix/ui/resources/themes").glob("*.toml")}
    assert shipped == {preset.id for preset in PRESETS if preset.id != DEFAULT_PRESET}
