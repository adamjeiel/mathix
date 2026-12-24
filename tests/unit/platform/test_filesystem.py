# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for filesystem helpers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from mathix.platform.filesystem import (
    FilesystemError,
    ensure_dir,
)


class TestFilesystem(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_fs_test_"))

    def tearDown(self):
        import shutil

        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_ensure_dir_creates_nested(self):
        """ensure_dir must create nested directories."""
        nested = self.tmp_dir / "a" / "b" / "c"
        ensure_dir(nested)
        self.assertTrue(nested.is_dir())

    def test_ensure_dir_raises_on_existing_file(self):
        """ensure_dir must raise if a file with the same name exists."""
        existing_file = self.tmp_dir / "file.txt"
        existing_file.write_text("content")
        with self.assertRaises(FilesystemError):
            ensure_dir(existing_file)
