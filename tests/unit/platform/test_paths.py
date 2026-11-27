# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for XDG path resolution.

These tests isolate the environment by overriding the XDG variables and HOME,
so they never depend on the machine running them. They verify both the
environment-driven behavior and the documented fallbacks.
"""

from __future__ import annotations

import unittest
from pathlib import Path
import os
import tempfile
from mathix.platform import paths

class TestPaths(unittest.TestCase):
    def setUp(self):
        self.env_cleanup = {}
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_path_test_"))

    def tearDown(self):
        for var, val in self.env_cleanup.items():
            if val is None:
                os.environ.pop(var, None)
            else:
                os.environ[var] = val
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def set_env(self, var, val):
        self.env_cleanup[var] = os.environ.get(var)
        os.environ[var] = val

    def del_env(self, var):
        self.env_cleanup[var] = os.environ.get(var)
        os.environ.pop(var, None)

    def test_config_dir_uses_xdg_config_home(self) -> None:
        """An absolute ``XDG_CONFIG_HOME`` must be honored."""
        cfg_dir = self.tmp_dir / "cfg"
        cfg_dir.mkdir()
        self.set_env("XDG_CONFIG_HOME", str(cfg_dir))
        self.assertEqual(paths.config_dir(), cfg_dir / "mathix")
        
    def test_config_dir_falls_back_to_home(self) -> None:
        """Without ``XDG_CONFIG_HOME`` the default ``~/.config`` is used."""
        self.del_env("XDG_CONFIG_HOME")
        self.set_env("HOME", str(self.tmp_dir))
        self.assertEqual(paths.config_dir(), self.tmp_dir / ".config" / "mathix")

    def test_empty_xdg_value_is_treated_as_unset(self) -> None:
        """An empty variable value must fall back, per the XDG specification."""
        self.set_env("XDG_DATA_HOME", "")
        self.set_env("HOME", str(self.tmp_dir))
        self.assertEqual(paths.data_dir(), self.tmp_dir / ".local" / "share" / "mathix")

    def test_relative_xdg_value_is_ignored(self) -> None:
        """A relative variable value must be ignored, per the XDG specification."""
        self.set_env("XDG_CACHE_HOME", "relative/cache")
        self.set_env("HOME", str(self.tmp_dir))
        self.assertEqual(paths.cache_dir(), self.tmp_dir / ".cache" / "mathix")

    def test_data_dir_uses_xdg_data_home(self) -> None:
        """An absolute ``XDG_DATA_HOME`` must be honored."""
        data_dir = self.tmp_dir / "data"
        data_dir.mkdir()
        self.set_env("XDG_DATA_HOME", str(data_dir))
        self.assertEqual(paths.data_dir(), data_dir / "mathix")

    def test_state_dir_uses_xdg_state_home(self) -> None:
        """An absolute ``XDG_STATE_HOME`` must be honored."""
        state_dir = self.tmp_dir / "state"
        state_dir.mkdir()
        self.set_env("XDG_STATE_HOME", str(state_dir))
        self.assertEqual(paths.state_dir(), state_dir / "mathix")

    def test_logs_dir_is_under_state_dir(self) -> None:
        """Logs must live in a ``logs`` subfolder of the state directory."""
        state_dir = self.tmp_dir / "state"
        state_dir.mkdir()
        self.set_env("XDG_STATE_HOME", str(state_dir))
        self.assertEqual(paths.logs_dir(), state_dir / "mathix" / "logs")

    def test_default_backup_dir_is_under_data_dir(self) -> None:
        """The default backup directory must live under the data directory."""
        data_dir = self.tmp_dir / "data"
        data_dir.mkdir()
        self.set_env("XDG_DATA_HOME", str(data_dir))
        self.assertEqual(paths.default_backup_dir(), data_dir / "mathix" / "backups")

    def test_library_metadata_dir_is_hidden_folder_in_root(self) -> None:
        """Library metadata must be a hidden ``.mathix`` folder inside the root."""
        library_root = self.tmp_dir / "my-library"
        self.assertEqual(paths.library_metadata_dir(library_root), library_root / ".mathix")
