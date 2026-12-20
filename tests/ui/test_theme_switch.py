# SPDX-License-Identifier: GPL-3.0-only
"""The theme changes while the app runs (needs PySide6)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from mathix.editor.palette import GRUVBOX_DARK, GRUVBOX_LIGHT
from mathix.platform.settings import Settings
from mathix.ui.dialogs.settings_dialog import SettingsDialog
from mathix.ui.themes.active import active_theme_name, set_active_theme
from mathix.ui.themes.manager import ThemeManager
from mathix.ui.themes.tokens import GRUVBOX_LIGHT_TOKENS, tokens_for
from mathix.ui.windows.main_window import MainWindow


@pytest.fixture
def app() -> Iterator[QApplication]:
    instance = QApplication.instance() or QApplication([])
    yield instance  # type: ignore[misc]
    set_active_theme("dark")


def test_an_explicit_choice_ignores_the_desktop(app: QApplication) -> None:
    manager = ThemeManager(app, "light")
    manager.system_is_dark = lambda: True  # type: ignore[method-assign]
    manager.start()
    assert manager.name == "light"
    assert active_theme_name() == "light"


def test_switching_emits_once_and_only_when_the_result_changes(app: QApplication) -> None:
    manager = ThemeManager(app, "dark")
    manager.start()
    seen: list[str] = []
    manager.changed.connect(seen.append)
    manager.set_setting("dark")  # same result: nothing to redraw
    manager.set_setting("light")
    manager.set_setting("light")
    assert seen == ["light"]


def test_system_follows_the_desktop_live(app: QApplication) -> None:
    manager = ThemeManager(app, "system")
    state = {"dark": True}
    manager.system_is_dark = lambda: state["dark"]  # type: ignore[method-assign]
    manager.start()
    seen: list[str] = []
    manager.changed.connect(seen.append)
    assert manager.name == "dark"
    state["dark"] = False
    manager._on_system_changed()
    assert seen == ["light"]


def test_an_explicit_choice_does_not_follow_the_desktop(app: QApplication) -> None:
    manager = ThemeManager(app, "dark")
    manager.system_is_dark = lambda: False  # type: ignore[method-assign]
    manager.start()
    seen: list[str] = []
    manager.changed.connect(seen.append)
    manager._on_system_changed()
    assert seen == []


def test_the_window_redraws_when_the_theme_changes(app: QApplication) -> None:
    manager = ThemeManager(app, "dark")
    manager.start()
    window = MainWindow(theme=manager)
    assert window.editor.editor_colors == GRUVBOX_DARK
    manager.set_setting("light")
    assert window.editor.editor_colors == GRUVBOX_LIGHT
    manager.set_setting("dark")
    assert window.editor.editor_colors == GRUVBOX_DARK
    window.deleteLater()


def test_saving_settings_switches_the_theme_live(app: QApplication) -> None:
    manager = ThemeManager(app, "dark")
    manager.start()
    window = MainWindow(theme=manager)
    window._apply_settings(Settings(theme="light"))
    assert manager.name == "light"
    assert window.editor.editor_colors == GRUVBOX_LIGHT
    window.deleteLater()


def test_the_settings_window_offers_and_returns_the_theme(app: QApplication) -> None:
    dialog = SettingsDialog(Settings(theme="light"))
    assert dialog.result_settings().theme == "light"
    dialog.set_values(Settings(theme="system"))
    assert dialog.result_settings().theme == "system"
    dialog.deleteLater()


def test_settings_preview_shows_changes_on_the_window_and_cancel_undoes_them(
    app: QApplication,
) -> None:
    manager = ThemeManager(app, "dark")
    manager.start()
    window = MainWindow(theme=manager)
    window._apply_settings(window._settings)
    dialog = SettingsDialog(window._settings, window, preview=window)
    dialog._theme.setCurrentIndex(dialog._theme.findData("light"))
    dialog._justify_text.setChecked(False)
    assert manager.name == "light"  # seen before OK
    assert window.editor.is_justified() is False
    dialog._preset.setCurrentIndex(dialog._preset.findData("e-ink"))
    assert tokens_for("light") != GRUVBOX_LIGHT_TOKENS
    dialog.reject()
    assert manager.name == "dark"
    assert window.editor.is_justified() is True
    assert tokens_for("light") == GRUVBOX_LIGHT_TOKENS
    dialog.deleteLater()
    window.deleteLater()
