# SPDX-License-Identifier: GPL-3.0-only
"""Consent for edits made by the app: first-run questions, settings, status badge, plain .md."""

from __future__ import annotations

from dataclasses import replace

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from mathix.editor.markdown.tables import format_table, split_row
from mathix.platform.config import load_settings
from mathix.platform.settings import Settings
from mathix.ui.dialogs.onboarding_dialog import OnboardingDialog
from mathix.ui.dialogs.settings_dialog import SettingsDialog
from mathix.ui.windows.main_window import MainWindow


@pytest.fixture(autouse=True)
def _own_config_folder(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "config"))


@pytest.fixture
def app() -> QApplication:
    return QApplication.instance() or QApplication([])  # type: ignore[return-value]


def test_nothing_is_allowed_by_default() -> None:
    settings = Settings()
    assert settings.auto_align_tables is False
    assert settings.relink_images_on_move is False
    assert settings.onboarding_done is False


def test_continue_waits_until_every_question_is_answered(app: QApplication) -> None:
    dialog = OnboardingDialog()
    assert not dialog._continue.isEnabled()
    assert not any(b.isChecked() for b in (*dialog._yes.values(), *dialog._no.values()))
    dialog._yes["auto_align_tables"].click()
    assert not dialog._continue.isEnabled()
    dialog._no["relink_images_on_move"].click()
    assert dialog._continue.isEnabled()
    assert dialog.answers() == {"auto_align_tables": True, "relink_images_on_move": False}
    saved = dialog.apply_to(Settings())
    assert saved.auto_align_tables and not saved.relink_images_on_move and saved.onboarding_done
    dialog.deleteLater()


def test_skip_and_closing_answer_no_to_everything(app: QApplication) -> None:
    dialog = OnboardingDialog()
    dialog._yes["auto_align_tables"].click()  # even a Yes is dropped when skipping
    dialog._skip.click()
    assert dialog.answers() == {"auto_align_tables": False, "relink_images_on_move": False}
    assert dialog.apply_to(Settings()).onboarding_done
    closed = OnboardingDialog()
    closed.reject()
    assert not any(closed.answers().values())
    dialog.deleteLater()
    closed.deleteLater()


def test_first_run_is_asked_once_and_saved(app: QApplication, monkeypatch) -> None:
    window = MainWindow()
    shown: list[int] = []

    def fake_exec(self: OnboardingDialog) -> int:
        shown.append(1)
        self._yes["auto_align_tables"].click()
        self._no["relink_images_on_move"].click()
        return 1

    monkeypatch.setattr(OnboardingDialog, "exec", fake_exec)
    assert window.run_onboarding_if_needed() is True
    assert window.run_onboarding_if_needed() is False  # never again
    assert shown == [1]
    stored = load_settings()
    assert stored.onboarding_done and stored.auto_align_tables
    assert not stored.relink_images_on_move
    assert window.editor._auto_align_tables is True
    window.deleteLater()


def test_status_badge_shows_whether_edits_are_allowed(app: QApplication) -> None:
    window = MainWindow()
    window._apply_settings(replace(Settings(), auto_align_tables=False))
    assert window._edit_badge.property("consent") == "off"
    assert "off" in window._edit_badge.text()
    window._apply_settings(replace(Settings(), relink_images_on_move=True))
    assert window._edit_badge.property("consent") == "on"
    assert "on" in window._edit_badge.text()
    window.deleteLater()


def test_settings_can_change_consent_later_and_open_on_behavior(app: QApplication) -> None:
    dialog = SettingsDialog(Settings(onboarding_done=True), initial_page="behavior")
    assert dialog._categories.currentRow() == dialog._page_ids.index("behavior")
    dialog._auto_align_tables.setChecked(True)
    dialog._relink_images.setChecked(True)
    result = dialog.result_settings()
    assert result.auto_align_tables and result.relink_images_on_move
    assert result.onboarding_done  # not asked again
    dialog._reset_page(dialog._page_ids.index("behavior"))
    assert not dialog.result_settings().auto_align_tables  # resetting takes permission back
    dialog.deleteLater()


def test_table_alignment_only_changes_spaces_and_dashes() -> None:
    """The app's edit is plain Markdown: same cells, same number of rows, no extra syntax."""
    raw = "| Produto | Preço |\n|:-|-:|\n| Teclado | R$ 10 |\n| Mouse | 5 |"
    tidy = format_table(raw.split("\n"))
    assert len(tidy) == 4
    for before, after in zip(raw.split("\n")[::2], tidy[::2], strict=True):
        assert [c.strip() for c in split_row(before)] == [c.strip() for c in split_row(after)]
    delimiter = [c.strip() for c in split_row(tidy[1])]
    assert all(set(c) <= set(":-") for c in delimiter)
    assert [c[0] == ":" for c in delimiter] == [True, False]
    assert [c[-1] == ":" for c in delimiter] == [False, True]
    assert not any(ch in "".join(tidy) for ch in "<>&\x00")
