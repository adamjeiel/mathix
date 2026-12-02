# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for filesystem helpers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from mathix.platform.filesystem import (
    FilesystemError,
    ensure_dir,
    is_within,
    list_files,
    remove_file,
    safe_copy_file,
    safe_copy_tree,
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

    def test_safe_copy_file(self):
        """safe_copy_file must copy content exactly."""
        src = self.tmp_dir / "src.txt"
        src.write_text("hello")
        dst = self.tmp_dir / "dst.txt"
        safe_copy_file(src, dst)
        self.assertEqual(dst.read_text(), "hello")

    def test_safe_copy_file_creates_parent_dir(self):
        """safe_copy_file must create destination parent directories."""
        src = self.tmp_dir / "src.txt"
        src.write_text("hello")
        dst = self.tmp_dir / "sub" / "dst.txt"
        safe_copy_file(src, dst)
        self.assertEqual(dst.read_text(), "hello")

    def test_safe_copy_file_refuses_symlink_by_default(self):
        """safe_copy_file must refuse symlinks unless follow_symlinks=True."""
        real = self.tmp_dir / "real.txt"
        real.write_text("real")
        link = self.tmp_dir / "link.txt"
        link.symlink_to(real)
        dst = self.tmp_dir / "dst.txt"

        with self.assertRaises(FilesystemError):
            safe_copy_file(link, dst)

        # With follow_symlinks=True it should work
        safe_copy_file(link, dst, follow_symlinks=True)
        self.assertEqual(dst.read_text(), "real")

    def test_safe_copy_tree(self):
        """safe_copy_tree must copy a directory tree."""
        src = self.tmp_dir / "src"
        src.mkdir()
        (src / "a.txt").write_text("a")
        (src / "sub").mkdir()
        (src / "sub" / "b.txt").write_text("b")

        dst = self.tmp_dir / "dst"
        safe_copy_tree(src, dst)

        self.assertTrue((dst / "a.txt").exists())
        self.assertEqual((dst / "a.txt").read_text(), "a")
        self.assertTrue((dst / "sub" / "b.txt").exists())
        self.assertEqual((dst / "sub" / "b.txt").read_text(), "b")

    def test_safe_copy_tree_refuses_existing_destination(self):
        """safe_copy_tree must fail if destination already exists."""
        src = self.tmp_dir / "src"
        src.mkdir()
        dst = self.tmp_dir / "dst"
        dst.mkdir()

        with self.assertRaises(FilesystemError):
            safe_copy_tree(src, dst)

    def test_list_files(self):
        """list_files must return sorted files matching pattern."""
        (self.tmp_dir / "a.txt").write_text("a")
        (self.tmp_dir / "b.md").write_text("b")
        (self.tmp_dir / "c.txt").write_text("c")
        (self.tmp_dir / "sub").mkdir()
        (self.tmp_dir / "sub" / "d.txt").write_text("d")

        # Non-recursive
        txt_files = list_files(self.tmp_dir, pattern="*.txt")
        self.assertEqual([p.name for p in txt_files], ["a.txt", "c.txt"])

        # Recursive
        all_txt = list_files(self.tmp_dir, pattern="*.txt", recursive=True)
        self.assertEqual([p.name for p in all_txt], ["a.txt", "c.txt", "d.txt"])

    def test_is_within(self):
        """is_within must correctly detect path containment."""
        base = self.tmp_dir / "base"
        base.mkdir()
        inside = base / "sub" / "file.txt"
        inside.parent.mkdir(parents=True)
        inside.write_text("x")
        outside = self.tmp_dir / "outside.txt"
        outside.write_text("y")

        self.assertTrue(is_within(base, inside))
        self.assertTrue(is_within(base, base))
        self.assertFalse(is_within(base, outside))

    def test_remove_file(self):
        """remove_file must delete a file and optionally ignore missing."""
        target = self.tmp_dir / "file.txt"
        target.write_text("content")
        remove_file(target)
        self.assertFalse(target.exists())

        # missing_ok=True (default) must not raise
        remove_file(target)

        # missing_ok=False must raise
        with self.assertRaises(FileNotFoundError):
            remove_file(target, missing_ok=False)
