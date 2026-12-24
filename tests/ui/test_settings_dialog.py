# SPDX-License-Identifier: GPL-3.0-only
"""Tests for the Settings window."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtWidgets import QApplication

    from mathix.platform.settings import Settings
    from mathix.ui.dialogs.settings_dialog import SettingsDialog

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestSettingsDialog(unittest.TestCase):
    def setUp(self) -> None:
        QApplication.instance() or QApplication(sys.argv)

    def test_defaults_round_trip(self) -> None:
        dialog = SettingsDialog(Settings())
        self.assertEqual(dialog.result_settings(), Settings())

    def test_custom_values_round_trip(self) -> None:
        custom = Settings(
            startup_mode="folder",
            startup_folder="/tmp/notes",
            editor_font_size=18,
            autosave_interval_ms=2500,
            show_grid=False,
            show_line_numbers=False,
            show_formula_popup=False,
            language="de",
            ui_font_size=13,
            sidebar_compact=False,
            sidebar_hide_delay_ms=900,
            backup_enabled=False,
            backup_interval_minutes=30,
            backup_keep=4,
            backup_directory="/tmp/bk",
        )
        dialog = SettingsDialog(custom)
        self.assertEqual(dialog.result_settings(), custom)

    def test_restore_defaults(self) -> None:
        dialog = SettingsDialog(Settings(editor_font_size=30, show_grid=False))
        dialog.set_values(Settings())
        self.assertEqual(dialog.result_settings(), Settings())

    def test_dependent_controls_are_disabled(self) -> None:
        dialog = SettingsDialog(Settings(backup_enabled=False, sidebar_compact=False))
        self.assertFalse(dialog._backup_interval.isEnabled())
        self.assertFalse(dialog._sidebar_delay.isEnabled())
        self.assertFalse(dialog._startup_folder_row.isEnabled())


if __name__ == "__main__":
    unittest.main()
