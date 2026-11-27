# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for global configuration storage."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
import unittest

from mathix.platform.config import load_config, save_config, get_config_value, set_config_value
from mathix.platform.paths import config_dir


class TestConfig(unittest.TestCase):
    def setUp(self):
        # Redirect config_dir to a temporary directory
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_config_test_"))
        # Monkey-patch config_dir to return our temp dir
        import mathix.platform.config as config_module
        import mathix.platform.paths as paths_module
        self._orig_config_dir = paths_module.config_dir
        paths_module.config_dir = lambda: self.tmp_dir
        config_module.config_dir = lambda: self.tmp_dir

    def tearDown(self):
        import shutil
        import mathix.platform.config as config_module
        import mathix.platform.paths as paths_module
        paths_module.config_dir = self._orig_config_dir
        config_module.config_dir = self._orig_config_dir
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_load_config_returns_defaults_when_missing(self):
        """Missing config file must return defaults."""
        cfg = load_config()
        self.assertEqual(cfg["theme"], "system")
        self.assertEqual(cfg["autosave_interval_ms"], 1000)

    def test_save_and_load_config(self):
        """Saving and loading must preserve values."""
        cfg = load_config()
        cfg["theme"] = "dark"
        cfg["autosave_interval_ms"] = 2000
        save_config(cfg)

        loaded = load_config()
        self.assertEqual(loaded["theme"], "dark")
        self.assertEqual(loaded["autosave_interval_ms"], 2000)

    def test_save_config_uses_atomic_write(self):
        """save_config must write atomically (no partial files)."""
        cfg = load_config()
        cfg["theme"] = "light"
        save_config(cfg)

        # Only the config file should exist, no temp leftovers
        files = list(self.tmp_dir.iterdir())
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].name, "config.json")

    def test_unknown_keys_are_ignored_on_save(self):
        """Keys not in DEFAULTS must not be persisted."""
        cfg = load_config()
        cfg["unknown_key"] = "should_not_appear"
        save_config(cfg)

        loaded = load_config()
        self.assertNotIn("unknown_key", loaded)

    def test_get_config_value(self):
        """get_config_value must return the stored value."""
        cfg = load_config()
        cfg["language"] = "en_US"
        save_config(cfg)
        self.assertEqual(get_config_value("language"), "en_US")

    def test_set_config_value(self):
        """set_config_value must update a single key."""
        set_config_value("math_toolbar_hide_delay_ms", 3000)
        self.assertEqual(get_config_value("math_toolbar_hide_delay_ms"), 3000)

    def test_corrupted_config_falls_back_to_defaults(self):
        """A corrupted JSON file must not crash; defaults are used."""
        config_file = self.tmp_dir / "config.json"
        config_file.write_text("{ not valid json }", encoding="utf-8")

        cfg = load_config()
        self.assertEqual(cfg["theme"], "system")  # default