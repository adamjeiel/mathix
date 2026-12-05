# SPDX-License-Identifier: GPL-3.0-only
"""Tests for the file stamp used to detect external edits."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from mathix.platform.file_stamp import changed_since, take_stamp


class TestFileStamp(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "note.md"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_missing_file_has_no_stamp(self) -> None:
        self.assertIsNone(take_stamp(self.path))

    def test_untouched_file_is_unchanged(self) -> None:
        self.path.write_text("a", encoding="utf-8")
        stamp = take_stamp(self.path)
        self.assertFalse(changed_since(self.path, stamp))

    def test_new_content_is_detected(self) -> None:
        self.path.write_text("a", encoding="utf-8")
        stamp = take_stamp(self.path)
        self.path.write_text("abc", encoding="utf-8")
        self.assertTrue(changed_since(self.path, stamp))

    def test_same_size_new_time_is_detected(self) -> None:
        self.path.write_text("a", encoding="utf-8")
        stamp = take_stamp(self.path)
        info = self.path.stat()
        os.utime(self.path, ns=(info.st_atime_ns, info.st_mtime_ns + 5_000_000_000))
        self.assertTrue(changed_since(self.path, stamp))

    def test_deleted_file_is_a_change(self) -> None:
        self.path.write_text("a", encoding="utf-8")
        stamp = take_stamp(self.path)
        self.path.unlink()
        self.assertTrue(changed_since(self.path, stamp))

    def test_still_missing_is_not_a_change(self) -> None:
        self.assertFalse(changed_since(self.path, None))

    def test_file_appearing_is_a_change(self) -> None:
        self.assertIsNone(take_stamp(self.path))
        self.path.write_text("a", encoding="utf-8")
        self.assertTrue(changed_since(self.path, None))
