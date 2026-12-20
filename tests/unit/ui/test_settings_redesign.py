# SPDX-License-Identifier: GPL-3.0-only
"""The reorganized Settings window: search, per-page reset, live preview, color editing."""

from __future__ import annotations

import tomllib
from dataclasses import fields, replace
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QSpinBox

from mathix.platform.settings import Settings
from mathix.ui.dialogs.settings_dialog import PREVIEW_FIELDS, SettingsDialog
from mathix.ui.themes.appearance import (
    TOKEN_GROUPS,
    Appearance,
    appearance_path,
    default_appearance_text,
    load_appearance,
    update_appearance_text,
)
from mathix.ui.themes.tokens import Tokens


class Recorder:
    """Stands in for the main window: remembers what the dialog asked to preview."""

    def __init__(self) -> None:
        self.settings: list[Settings] = []
        self.appearances: list[Appearance | None] = []

    def preview_settings(self, settings: Settings) -> None:
        self.settings.append(settings)

    def preview_appearance(self, appearance: Appearance | None) -> None:
        self.appearances.append(appearance)


@pytest.fixture(autouse=True)
def _own_config_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each test starts without an appearance file (saving one would otherwise leak)."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "config"))


@pytest.fixture
def app() -> QApplication:
    return QApplication.instance() or QApplication([])  # type: ignore[return-value]


def _visible_titles(dialog: SettingsDialog) -> list[str]:
    box = dialog._categories
    return [box.item(i).text() for i in range(box.count()) if not box.item(i).isHidden()]


# -- text helpers (no window) ----------------------------------------------------------


def test_color_groups_cover_real_colors_once() -> None:
    names = [name for _group, group_fields in TOKEN_GROUPS for name in group_fields]
    assert len(names) == len(set(names))
    colors = {f.name for f in fields(Tokens)} - {"radius", "radius_small"}
    assert set(names) <= colors
    assert [group for group, _ in TOKEN_GROUPS] == ["primary", "secondary", "accent"]


def test_update_appearance_text_replaces_adds_and_keeps_the_rest() -> None:
    text = default_appearance_text()
    new = update_appearance_text(
        text, {"dark.interface": {"accent": "#112233"}, "light.interface": {"danger": "#445566"}}
    )
    data = tomllib.loads(new)
    assert data["dark"]["interface"]["accent"] == "#112233"
    assert data["light"]["interface"]["danger"] == "#445566"
    assert data["dark"]["interface"]["canvas"] == tomllib.loads(text)["dark"]["interface"]["canvas"]
    assert "# focus ring" in new  # comments survive
    assert update_appearance_text(new, {}) == new


def test_update_appearance_text_adds_missing_keys_and_tables() -> None:
    new = update_appearance_text(
        '[dark.interface]\ncanvas = "#000000"\n', {"dark.interface": {"accent": "#ffffff"}}
    )
    assert tomllib.loads(new)["dark"]["interface"] == {"canvas": "#000000", "accent": "#ffffff"}
    assert tomllib.loads(update_appearance_text("", {"light.interface": {"text": "#010101"}}))[
        "light"
    ]["interface"] == {"text": "#010101"}


# -- the window ---------------------------------------------------------------------------


def test_pages_are_grouped_by_purpose(app: QApplication) -> None:
    dialog = SettingsDialog(Settings())
    assert _visible_titles(dialog) == [
        "General",
        "Appearance",
        "Editor",
        "Behavior",
        "Backup",
        "Markdown",
    ]
    dialog.deleteLater()


def test_every_control_has_a_tooltip(app: QApplication) -> None:
    dialog = SettingsDialog(Settings())
    names = [
        name
        for name, value in vars(dialog).items()
        if isinstance(value, (QCheckBox, QComboBox, QSpinBox)) and not name.startswith("_search")
    ]
    assert len(names) >= 18
    assert [name for name in names if not getattr(dialog, name).toolTip()] == []
    dialog.deleteLater()


def test_search_hides_other_options_and_categories(app: QApplication) -> None:
    dialog = SettingsDialog(Settings())
    dialog._search.setText("backup")
    assert _visible_titles(dialog) == ["Backup"]
    assert dialog._categories.currentRow() == 4
    dialog._search.setText("zzzzqqq")
    assert _visible_titles(dialog) == []
    assert not dialog._no_match.isHidden()
    dialog._search.setText("")
    assert len(_visible_titles(dialog)) == 6
    assert dialog._no_match.isHidden()
    dialog.deleteLater()


def test_search_finds_an_option_by_its_tooltip(app: QApplication) -> None:
    dialog = SettingsDialog(Settings())
    dialog._search.setText("ragged")  # only the justify tooltip says this
    assert _visible_titles(dialog) == ["Editor"]
    dialog.deleteLater()


def test_page_reset_only_touches_its_own_page(app: QApplication) -> None:
    custom = replace(Settings(), editor_font_size=20, backup_keep=3, justify_text=False)
    dialog = SettingsDialog(custom)
    dialog._reset_page(dialog._page_ids.index("editor"))
    result = dialog.result_settings()
    assert result.editor_font_size == Settings().editor_font_size
    assert result.justify_text is True
    assert result.backup_keep == 3
    dialog.deleteLater()


def test_restore_defaults_resets_everything_and_the_scheme(app: QApplication) -> None:
    rec = Recorder()
    dialog = SettingsDialog(Settings(editor_font_size=30, theme="light"), preview=rec)
    dialog._preset.setCurrentIndex(dialog._preset.findData("catppuccin"))
    dialog.restore_defaults()
    assert dialog.result_settings() == Settings()
    assert dialog._preset.currentData() == "gruvbox"
    dialog.deleteLater()


def test_visual_changes_are_previewed_and_cancel_restores(app: QApplication) -> None:
    rec = Recorder()
    original = Settings()
    dialog = SettingsDialog(original, preview=rec)
    assert rec.settings == []  # opening the window previews nothing
    dialog._theme.setCurrentIndex(dialog._theme.findData("light"))
    dialog._justify_text.setChecked(False)
    assert rec.settings[-1].theme == "light"
    assert rec.settings[-1].justify_text is False
    dialog.reject()
    assert rec.settings[-1] == original
    assert rec.appearances[-1] is None
    dialog.deleteLater()


def test_non_visual_changes_are_not_previewed(app: QApplication) -> None:
    rec = Recorder()
    dialog = SettingsDialog(Settings(), preview=rec)
    dialog._backup_keep.setValue(5)
    dialog._autosave_ms.setValue(2000)
    assert rec.settings == []
    assert "backup_keep" not in PREVIEW_FIELDS
    dialog.deleteLater()


def test_choosing_a_scheme_previews_it_without_writing(app: QApplication) -> None:
    rec = Recorder()
    dialog = SettingsDialog(Settings(), preview=rec)
    dialog._preset.setCurrentIndex(dialog._preset.findData("catppuccin"))
    shown = rec.appearances[-1]
    assert shown is not None
    assert shown.dark_tokens != load_appearance().dark_tokens
    assert not appearance_path().exists()
    dialog.deleteLater()


def test_editing_a_color_previews_resets_and_saves(app: QApplication) -> None:
    rec = Recorder()
    dialog = SettingsDialog(Settings(theme="dark"), preview=rec)
    colors = dialog._colors
    base = str(load_appearance().dark_tokens.accent)
    colors.set_color("accent", "#123456")
    assert rec.appearances[-1] is not None
    assert rec.appearances[-1].dark_tokens.accent == "#123456"
    assert colors.color_of("accent") == "#123456"
    assert colors._resets["accent"].isEnabled()
    colors.reset_color("accent")  # the row's own reset button
    assert colors.color_of("accent") == base
    assert dialog._overrides["dark"] == {}
    colors.set_color("accent", "#654321")
    colors.set_color("select_bg", "rgba(1, 2, 3, 0.5)")
    dialog.accept()
    saved = load_appearance()
    assert saved.dark_tokens.accent == "#654321"
    assert saved.dark_tokens.select_bg == "rgba(1, 2, 3, 0.5)"
    assert saved.light_tokens == load_appearance().light_tokens
    assert rec.appearances[-1] is None  # after saving, the screen follows the file
    dialog.deleteLater()


def test_reset_all_colors_drops_every_tweak(app: QApplication) -> None:
    dialog = SettingsDialog(Settings(theme="light"))
    dialog._colors.set_color("canvas", "#ffffff")
    dialog._colors.set_color("text", "#000000")
    assert dialog._colors.reset_all_button.isEnabled()
    dialog._colors.reset_all_button.click()
    assert dialog._overrides == {"dark": {}, "light": {}}
    assert not dialog._colors.reset_all_button.isEnabled()
    dialog.deleteLater()


def test_accepting_without_color_changes_writes_nothing(app: QApplication) -> None:
    dialog = SettingsDialog(Settings())
    dialog.accept()
    assert not Path(appearance_path()).exists()
    dialog.deleteLater()


def test_applying_a_scheme_on_ok_writes_it(app: QApplication) -> None:
    dialog = SettingsDialog(Settings())
    dialog._preset.setCurrentIndex(dialog._preset.findData("e-ink"))
    dialog.accept()
    assert appearance_path().exists()
    from mathix.ui.themes.presets import current_preset_id

    assert current_preset_id() == "e-ink"
    dialog.deleteLater()
