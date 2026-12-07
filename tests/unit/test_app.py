# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for application startup and bootstrap."""

from __future__ import annotations

import os
import sys
import unittest
from unittest import mock

from mathix.app import main, prefer_system_dialogs


class TestAppBootstrap(unittest.TestCase):
    def test_main_returns_success_code(self):
        """Application main entry point must return exit code 0."""
        # Run in headless/status mode
        code = main(headless=True)
        self.assertEqual(code, 0)


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux-only behaviour")
class TestPreferSystemDialogs(unittest.TestCase):
    def test_sets_portal_theme_when_unset(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("QT_QPA_PLATFORMTHEME", None)
            prefer_system_dialogs()
            self.assertEqual(os.environ["QT_QPA_PLATFORMTHEME"], "xdgdesktopportal")

    def test_keeps_a_value_chosen_by_the_user(self) -> None:
        with mock.patch.dict(os.environ, {"QT_QPA_PLATFORMTHEME": "gtk3"}):
            prefer_system_dialogs()
            self.assertEqual(os.environ["QT_QPA_PLATFORMTHEME"], "gtk3")


def test_version_option_prints_the_version(capsys) -> None:
    from mathix import __version__
    from mathix.app import main

    assert main(argv=["mathix", "--version"]) == 0
    assert capsys.readouterr().out.strip() == f"Mathix {__version__}"


def test_help_option_lists_the_options(capsys) -> None:
    from mathix.app import main

    assert main(argv=["mathix", "--help"]) == 0
    out = capsys.readouterr().out
    for option in ("--version", "--install-desktop", "--uninstall-desktop", "--headless"):
        assert option in out


def test_install_and_uninstall_desktop_use_the_users_data_folder(
    tmp_path, monkeypatch, capsys
) -> None:
    from mathix.app import main

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr("mathix.platform.desktop_entry._refresh_desktop_caches", lambda *_: None)
    assert main(argv=["mathix", "--install-desktop"]) == 0
    launcher = tmp_path / "applications" / "mathix.desktop"
    assert launcher.is_file()
    assert (tmp_path / "icons" / "hicolor" / "256x256" / "apps" / "mathix.png").is_file()
    assert main(argv=["mathix", "--uninstall-desktop"]) == 0
    assert not launcher.exists()
    capsys.readouterr()
