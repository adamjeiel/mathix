# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for filesystem repository implementations."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from mathix.core.models import Library
from mathix.core.repositories import JsonLibraryRepository, RepositoryError


class TestJsonLibraryRepository(unittest.TestCase):
    def setUp(self):
        # Create a unique temporary directory for each test method
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_librepo_test_"))
        self.registry = self.tmp_dir / "libraries.json"
        self.repo = JsonLibraryRepository(registry_path=self.registry)

    def tearDown(self):

        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_add_and_get_library(self):
        """Add and retrieve a library by ID."""
        lib = Library.create("Test Lib", self.tmp_dir / "lib1")
        self.repo.add(lib)
        retrieved = self.repo.get(lib.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "Test Lib")
        self.assertEqual(retrieved.root_path, lib.root_path)

    def test_get_by_path(self):
        """Retrieve library by root path."""
        lib = Library.create("Test", self.tmp_dir / "lib1")
        self.repo.add(lib)
        retrieved = self.repo.get_by_path(self.tmp_dir / "lib1")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.id, lib.id)

    def test_list_all(self):
        """List all registered libraries."""
        lib1 = Library.create("Lib 1", self.tmp_dir / "lib1")
        lib2 = Library.create("Lib 2", self.tmp_dir / "lib2")
        self.repo.add(lib1)
        self.repo.add(lib2)
        all_libs = self.repo.list_all()
        self.assertEqual(len(all_libs), 2)

    def test_update_library(self):
        """Update library metadata."""
        lib = Library.create("Old Name", self.tmp_dir / "lib1")
        self.repo.add(lib)
        updated = Library(
            id=lib.id,
            name="New Name",
            root_path=lib.root_path,
            created_at=lib.created_at,
            updated_at=lib.updated_at,
        )
        self.repo.update(updated)
        retrieved = self.repo.get(lib.id)
        self.assertEqual(retrieved.name, "New Name")

    def test_remove_library(self):
        """Remove a library from registry."""
        lib = Library.create("Test", self.tmp_dir / "lib1")
        self.repo.add(lib)
        self.repo.remove(lib.id)
        self.assertIsNone(self.repo.get(lib.id))

    def test_active_library(self):
        """Set and get active library."""
        lib1 = Library.create("Lib 1", self.tmp_dir / "lib1")
        lib2 = Library.create("Lib 2", self.tmp_dir / "lib2")
        self.repo.add(lib1)
        self.repo.add(lib2)
        self.repo.set_active(lib1.id)
        active = self.repo.get_active()
        self.assertEqual(active.id, lib1.id)
        self.repo.set_active(lib2.id)
        active = self.repo.get_active()
        self.assertEqual(active.id, lib2.id)
        self.repo.set_active(None)
        self.assertIsNone(self.repo.get_active())

    def test_duplicate_path_raises(self):
        """Adding library with same path must raise."""
        lib1 = Library.create("Lib 1", self.tmp_dir / "lib1")
        self.repo.add(lib1)
        lib2 = Library.create("Lib 2", self.tmp_dir / "lib1")  # same path
        with self.assertRaises(RepositoryError):
            self.repo.add(lib2)
