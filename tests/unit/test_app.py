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
