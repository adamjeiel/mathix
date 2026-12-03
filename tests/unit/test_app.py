# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for application startup and bootstrap."""

from __future__ import annotations

import unittest

from mathix.app import main


class TestAppBootstrap(unittest.TestCase):
    def test_main_returns_success_code(self):
        """Application main entry point must return exit code 0."""
        # Run in headless/status mode
        code = main(headless=True)
        self.assertEqual(code, 0)
