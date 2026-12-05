# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for core domain models."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from uuid import UUID

from mathix.core.models import Library


class TestLibrary(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_lib_test_"))

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_create_library(self):
        """Library.create must generate UUID, resolve path, set timestamps."""
        lib = Library.create("My Library", self.tmp_dir / "mylib")
        self.assertIsInstance(lib.id, UUID)
        self.assertEqual(lib.name, "My Library")
        self.assertEqual(lib.root_path, (self.tmp_dir / "mylib").resolve())
        self.assertIsNotNone(lib.created_at)
        self.assertEqual(lib.created_at, lib.updated_at)

    def test_library_metadata_dir(self):
        """metadata_dir must return .mathix inside root."""
        lib = Library.create("Test", self.tmp_dir / "lib")
        expected = lib.root_path / ".mathix"
        self.assertEqual(lib.metadata_dir(), expected)

    def test_library_notes_dir(self):
        """notes_dir must return the root path."""
        lib = Library.create("Test", self.tmp_dir / "lib")
        self.assertEqual(lib.notes_dir(), lib.root_path)
