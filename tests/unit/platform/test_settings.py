# SPDX-License-Identifier: GPL-3.0-only
"""Tests for typed settings: defaults, validation and saving (nothing touches the real config)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mathix.platform.config import load_settings, save_settings
from mathix.platform.settings import LIMITS, Settings, settings_from_dict, settings_to_dict


class TestValidation(unittest.TestCase):
    def test_empty_data_gives_defaults(self) -> None:
        self.assertEqual(settings_from_dict({}), Settings())

    def test_valid_values_are_kept(self) -> None:
        data = {"editor_font_size": 14, "show_grid": False, "startup_mode": "folder"}
        result = settings_from_dict(data)
        self.assertEqual(result.editor_font_size, 14)
        self.assertFalse(result.show_grid)
        self.assertEqual(result.startup_mode, "folder")

    def test_language_accepts_system_and_the_supported_codes_only(self) -> None:
        self.assertEqual(Settings().language, "system")
        for code in ("system", "en", "pt_BR", "es", "de"):
            with self.subTest(code=code):
                self.assertEqual(settings_from_dict({"language": code}).language, code)
        for bad in ("klingon", "pt-br", "", 5):
            with self.subTest(bad=bad):
                self.assertEqual(settings_from_dict({"language": bad}).language, "system")

    def test_numbers_are_clamped_to_limits(self) -> None:
        for name, (low, high) in LIMITS.items():
            with self.subTest(name=name):
                self.assertEqual(getattr(settings_from_dict({name: low - 1000}), name), low)
                self.assertEqual(getattr(settings_from_dict({name: high + 1000}), name), high)

    def test_wrong_types_fall_back_to_defaults(self) -> None:
        defaults = Settings()
        bad = {
            "editor_font_size": "big",
            "show_grid": "yes",
            "backup_keep": True,  # a bool is not a number here
            "startup_folder": 42,
            "startup_mode": "banana",
        }
        result = settings_from_dict(bad)
        self.assertEqual(result, defaults)

    def test_unknown_keys_are_ignored(self) -> None:
        self.assertEqual(settings_from_dict({"nope": 1}), Settings())

    def test_dict_round_trip(self) -> None:
        custom = Settings(editor_font_size=20, backup_enabled=False, startup_folder="/tmp/x")
        self.assertEqual(settings_from_dict(settings_to_dict(custom)), custom)


class TestSaveLoad(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mathix_settings_")
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        patcher = mock.patch("mathix.platform.config.config_dir", return_value=self.dir)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_defaults_when_no_file(self) -> None:
        self.assertEqual(load_settings(), Settings())

    def test_save_then_load(self) -> None:
        custom = Settings(editor_font_size=18, sidebar_compact=False, backup_keep=3)
        save_settings(custom)
        self.assertEqual(load_settings(), custom)

    def test_other_keys_of_the_file_survive(self) -> None:
        (self.dir / "config.json").write_text(
            json.dumps({"math_toolbar_hide_delay_ms": 3000}), encoding="utf-8"
        )
        save_settings(Settings(editor_font_size=15))
        saved = json.loads((self.dir / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["math_toolbar_hide_delay_ms"], 3000)
        self.assertEqual(saved["editor_font_size"], 15)

    def test_corrupt_values_in_the_file_do_not_crash(self) -> None:
        (self.dir / "config.json").write_text(
            json.dumps({"editor_font_size": "x", "backup_keep": -5}), encoding="utf-8"
        )
        loaded = load_settings()
        self.assertEqual(loaded.editor_font_size, Settings().editor_font_size)
        self.assertEqual(loaded.backup_keep, LIMITS["backup_keep"][0])


if __name__ == "__main__":
    unittest.main()


def test_attachment_folder_is_checked() -> None:
    from mathix.platform.settings import DEFAULT_ATTACHMENT_FOLDER, clean_attachment_folder

    assert clean_attachment_folder("Anexos") == "Anexos"
    assert clean_attachment_folder(" midia\\imagens/ ") == "midia/imagens"
    for bad in ("", "  ", "/etc", "..", "a/../b", "C:\\x", "a//b", "x?y"):
        assert clean_attachment_folder(bad) == DEFAULT_ATTACHMENT_FOLDER, bad
    assert settings_from_dict({"attachment_folder": 5}).attachment_folder == "Anexos"
    assert settings_from_dict({"attachment_folder": "fotos"}).attachment_folder == "fotos"
