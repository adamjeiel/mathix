# SPDX-License-Identifier: GPL-3.0-only
"""Visual polish: motion helpers, the themed button, spinner, empty states, symbol panel fade."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QPointF
from PySide6.QtGui import QEnterEvent
from PySide6.QtWidgets import QApplication, QGraphicsDropShadowEffect, QLabel, QWidget

from mathix.core.models import Library
from mathix.platform.settings import Settings, settings_from_dict, settings_to_dict
from mathix.ui.dialogs.search_dialog import SearchDialog
from mathix.ui.dialogs.settings_dialog import SettingsDialog
from mathix.ui.widgets.buttons import Button
from mathix.ui.widgets.empty_state import EmptyState, EmptyStateOverlay
from mathix.ui.widgets.motion import (
    FadeStackedWidget,
    fade_in,
    fade_out,
    motion_enabled,
    set_motion_enabled,
    soft_shadow,
)
from mathix.ui.widgets.spinner import Spinner
from mathix.ui.windows.main_window import MainWindow


@pytest.fixture(autouse=True)
def _config_and_motion(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "config"))
    yield
    set_motion_enabled(True)


@pytest.fixture
def app() -> QApplication:
    return QApplication.instance() or QApplication([])  # type: ignore[return-value]


# -- the switch and the helpers -------------------------------------------------------


def test_animations_setting_defaults_on_and_round_trips() -> None:
    assert Settings().animations is True
    assert settings_from_dict(settings_to_dict(Settings(animations=False))).animations is False
    assert settings_from_dict({"animations": "no"}).animations is True


def test_fade_in_removes_its_temporary_effect(app: QApplication, qtbot) -> None:
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.show()
    set_motion_enabled(True)
    fade_in(widget, 40)
    assert widget.graphicsEffect() is not None
    qtbot.waitUntil(lambda: widget.graphicsEffect() is None, timeout=2000)


def test_fade_out_calls_back_when_done_and_at_once_without_motion(app, qtbot) -> None:
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.show()
    done: list[int] = []
    set_motion_enabled(True)
    fade_out(widget, lambda: done.append(1), 40)
    assert done == []
    qtbot.waitUntil(lambda: done == [1], timeout=2000)
    set_motion_enabled(False)
    fade_out(widget, lambda: done.append(2))
    assert done == [1, 2]
    assert not motion_enabled()


def test_soft_shadow_is_a_drop_shadow(app: QApplication) -> None:
    widget = QWidget()
    effect = soft_shadow(widget)
    assert isinstance(effect, QGraphicsDropShadowEffect)
    assert widget.graphicsEffect() is effect
    widget.deleteLater()


def test_fade_stack_changes_page_and_fades_it_in(app, qtbot) -> None:
    stack = FadeStackedWidget()
    qtbot.addWidget(stack)
    first, second = QLabel("a"), QLabel("b")
    stack.addWidget(first)
    stack.addWidget(second)
    stack.show()
    set_motion_enabled(True)
    stack.setCurrentIndex(1)
    assert stack.currentWidget() is second
    assert second.graphicsEffect() is not None
    qtbot.waitUntil(lambda: second.graphicsEffect() is None, timeout=2000)


# -- the button ------------------------------------------------------------------------


def test_button_glides_to_hover_and_back(app, qtbot) -> None:
    button = Button("Save")
    qtbot.addWidget(button)
    button.show()
    set_motion_enabled(True)
    assert button.hover_progress() == 0.0
    button.enterEvent(QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1)))
    qtbot.waitUntil(lambda: button.hover_progress() == 1.0, timeout=2000)
    button.leaveEvent(QEvent(QEvent.Type.Leave))
    qtbot.waitUntil(lambda: button.hover_progress() == 0.0, timeout=2000)


def test_button_without_motion_changes_at_once(app, qtbot) -> None:
    button = Button("Save")
    qtbot.addWidget(button)
    set_motion_enabled(False)
    button.enterEvent(QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1)))
    assert button.hover_progress() == 1.0


def test_every_variant_paints_in_every_state(app, qtbot) -> None:
    for variant in ("secondary", "primary", "ghost", "tile"):
        for enabled in (True, False):
            button = Button("Σ" if variant == "tile" else "Text", variant=variant)  # type: ignore[arg-type]
            qtbot.addWidget(button)
            button.setEnabled(enabled)
            button.resize(button.sizeHint())
            assert not button.grab().isNull()
    assert Button("x", variant="tile").sizeHint().width() == 40


def test_a_default_button_looks_primary_and_the_text_is_never_clipped(app, qtbot) -> None:
    button = Button("A rather long caption")
    qtbot.addWidget(button)
    assert button.sizeHint().width() >= button.fontMetrics().horizontalAdvance(button.text())
    assert button.sizeHint().height() >= 32


# -- spinner and empty states ------------------------------------------------------------


def test_spinner_only_turns_while_visible_and_with_motion(app, qtbot) -> None:
    spinner = Spinner()
    qtbot.addWidget(spinner)
    set_motion_enabled(True)
    assert not spinner.is_spinning()
    spinner.show()
    assert spinner.is_spinning()
    spinner.hide()
    assert not spinner.is_spinning()
    set_motion_enabled(False)
    spinner.show()
    assert not spinner.is_spinning()


def test_empty_state_overlay_is_centered_and_follows_the_host(app, qtbot) -> None:
    host = QWidget()
    qtbot.addWidget(host)
    host.resize(800, 500)
    overlay = EmptyStateOverlay(host)
    overlay.show_with("Title", "Hint", "Go")
    host.show()
    clicks: list[int] = []
    overlay.card.action_clicked.connect(lambda: clicks.append(1))
    overlay.card.action.click()
    assert clicks == [1]
    center = overlay.card.geometry().center()
    assert abs(center.x() - 400) <= 2 and abs(center.y() - 250) <= 2
    host.resize(600, 300)
    QApplication.processEvents()
    center = overlay.card.geometry().center()
    assert abs(center.x() - 300) <= 2 and abs(center.y() - 150) <= 2
    overlay.show_with("Only text", "No button", None)
    assert overlay.card.action.isHidden()


# -- screens ---------------------------------------------------------------------------


def test_main_window_shows_the_right_empty_card_and_hides_it_when_writing(
    app, tmp_path: Path
) -> None:
    set_motion_enabled(False)
    window = MainWindow()
    window.show()
    window._current_library = None
    window._refresh_empty_state()
    assert window._empty_state.isVisible()
    assert window._empty_state.card.texts()[0] == "No library open"
    window._current_library = Library.create(name="L", root_path=tmp_path)
    window._refresh_empty_state()
    assert window._empty_state.card.texts()[0] == "Nothing open yet"
    window.editor.setPlainText("hello")
    assert not window._empty_state.isVisible()
    window.editor.setPlainText("")
    assert window._empty_state.isVisible()
    window.deleteLater()


def test_empty_card_button_starts_the_right_action(app, monkeypatch, tmp_path: Path) -> None:
    set_motion_enabled(False)
    window = MainWindow()
    calls: list[str] = []
    monkeypatch.setattr(window, "_open_library", lambda: calls.append("library"))
    monkeypatch.setattr(window, "_new_note_from_shortcut", lambda: calls.append("note"))
    window._current_library = None
    window._on_empty_action()
    window._current_library = Library.create(name="L", root_path=tmp_path)
    window._on_empty_action()
    assert calls == ["library", "note"]
    window.deleteLater()


def test_symbols_button_fades_the_panel_out_and_in(app, qtbot) -> None:
    set_motion_enabled(True)
    window = MainWindow()
    window.show()
    dock = window._math_dock
    assert dock.isVisible()
    window._toggle_symbols()
    qtbot.waitUntil(lambda: not dock.isVisible(), timeout=3000)
    assert window._symbols_toggle.isChecked() is False
    window._toggle_symbols()
    assert dock.isVisible()
    qtbot.waitUntil(lambda: window.math_toolbar.graphicsEffect() is None, timeout=3000)
    window.deleteLater()


def test_animations_setting_reaches_the_window_and_the_dialog(app) -> None:
    window = MainWindow()
    window._apply_settings(replace(window._settings, animations=False))
    assert not motion_enabled()
    assert window._sidebar_host._animated is False
    window._apply_settings(replace(window._settings, animations=True))
    assert motion_enabled()
    dialog = SettingsDialog(Settings(animations=False))
    assert dialog._animations.toolTip()
    assert dialog.result_settings().animations is False
    dialog._reset_page(dialog._page_ids.index("appearance"))
    assert dialog.result_settings().animations is True
    dialog.deleteLater()
    window.deleteLater()


def test_search_dialog_shows_cards_and_a_spinner_while_searching(
    app, qtbot, tmp_path: Path
) -> None:
    (tmp_path / "a.md").write_text("alpha beta\n", encoding="utf-8")
    dialog = SearchDialog()
    qtbot.addWidget(dialog)
    dialog.open_for(tmp_path)
    assert dialog._body.currentWidget() is dialog._card  # nothing typed yet: a friendly card
    dialog._input.setText("alpha")
    dialog._start_search()
    assert dialog._body.currentWidget() is dialog._results
    qtbot.waitUntil(lambda: not dialog._spinner.isVisible(), timeout=5000)
    assert dialog._results.count() == 1
    dialog._input.setText("zzzzzz")
    dialog._start_search()
    qtbot.waitUntil(lambda: dialog._body.currentWidget() is dialog._card, timeout=5000)
    assert dialog._card.texts()[0] == "No results."
    dialog.close()


def test_empty_state_card_is_plain_text_widget_tree(app) -> None:
    card = EmptyState("T", "H")
    assert card.action.isHidden()
    assert card.texts() == ("T", "H")
    card.deleteLater()
