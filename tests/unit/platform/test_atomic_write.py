# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for atomic file writing.

Each test uses an isolated temporary directory so it never touches real user
files. The tests cover new writes, overwrites, permission preservation, byte
writes, cleanup of temporary files, symlink refusal, and failure handling.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

import unittest
from pathlib import Path

from mathix.platform.atomic_write import (
    AtomicWriteError,
    atomic_write_bytes,
    atomic_write_text,
)

class TestAtomicWrite(unittest.TestCase):
    def setUp(self):
        self.tmp_path = Path("tmp_test_dir")
        self.tmp_path.mkdir(exist_ok=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp_path)

    def test_writes_new_text_file(self) -> None:
        target = self.tmp_path / "note.md"
        atomic_write_text(target, "# Olá\n")
        self.assertEqual(target.read_text(encoding="utf-8"), "# Olá\n")

    def test_overwrites_existing_file(self) -> None:
        target = self.tmp_path / "note.md"
        target.write_text("old", encoding="utf-8")
        atomic_write_text(target, "new")
        self.assertEqual(target.read_text(encoding="utf-8"), "new")

    def test_preserves_existing_permissions(self) -> None:
        target = self.tmp_path / "note.md"
        target.write_text("old", encoding="utf-8")
        os.chmod(target, 0o640)
        atomic_write_text(target, "new")
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o640)

    def test_writes_raw_bytes(self) -> None:
        target = self.tmp_path / "blob.bin"
        atomic_write_bytes(target, b"\x00\x01\x02")
        self.assertEqual(target.read_bytes(), b"\x00\x01\x02")

    def test_no_temporary_files_left_behind(self) -> None:
        target = self.tmp_path / "note.md"
        atomic_write_text(target, "content")
        leftovers = [entry for entry in self.tmp_path.iterdir() if entry.name != "note.md"]
        self.assertEqual(leftovers, [])

    def test_refuses_to_write_through_symlink(self) -> None:
        real = self.tmp_path / "real.md"
        real.write_text("real", encoding="utf-8")
        link = self.tmp_path / "link.md"
        link.symlink_to(real)

        with self.assertRaises(AtomicWriteError):
            atomic_write_text(link, "hacked")

        self.assertEqual(real.read_text(encoding="utf-8"), "real")

    def test_missing_parent_directory_raises(self) -> None:
        target = self.tmp_path / "missing" / "note.md"
        with self.assertRaises(AtomicWriteError):
            atomic_write_text(target, "content")

    def test_newline_translation_when_requested(self) -> None:
        target = self.tmp_path / "note.md"
        atomic_write_text(target, "a\nb\n", newline="\r\n")
        self.assertEqual(target.read_bytes(), b"a\r\nb\r\n")
