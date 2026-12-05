# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for core domain services."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from mathix.core.repositories import JsonLibraryRepository
from mathix.core.services import LibraryService, ServiceError


class TestLibraryService(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_libsvc_test_"))
        self.repo = JsonLibraryRepository(registry_path=self.tmp_dir / "libraries.json")
        self.service = LibraryService(self.repo)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_create_library(self):
        """Create a new library."""
        lib = self.service.create_library("My Library", self.tmp_dir / "mylib")
        self.assertEqual(lib.name, "My Library")
        self.assertEqual(self.repo.get(lib.id).name, "My Library")

    def test_create_library_duplicate_path_raises(self):
        """Creating library at same path must raise."""
        self.service.create_library("Lib 1", self.tmp_dir / "lib")
        with self.assertRaises(ServiceError):
            self.service.create_library("Lib 2", self.tmp_dir / "lib")

    def test_get_library(self):
        """Retrieve library by ID."""
        lib = self.service.create_library("Test", self.tmp_dir / "lib")
        retrieved = self.service.get_library(lib.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.id, lib.id)

    def test_list_libraries(self):
        """List all libraries."""
        self.service.create_library("Lib 1", self.tmp_dir / "lib1")
        self.service.create_library("Lib 2", self.tmp_dir / "lib2")
        libs = self.service.list_libraries()
        self.assertEqual(len(libs), 2)

    def test_set_active_library(self):
        """Set and get active library."""
        lib1 = self.service.create_library("Lib 1", self.tmp_dir / "lib1")
        lib2 = self.service.create_library("Lib 2", self.tmp_dir / "lib2")
        self.service.set_active_library(lib1.id)
        self.assertEqual(self.service.get_active_library().id, lib1.id)
        self.service.set_active_library(lib2.id)
        self.assertEqual(self.service.get_active_library().id, lib2.id)
        self.service.set_active_library(None)
        self.assertIsNone(self.service.get_active_library())

    def test_unregister_library(self):
        """Unregister a library."""
        lib = self.service.create_library("Test", self.tmp_dir / "lib")
        self.service.unregister_library(lib.id)
        self.assertIsNone(self.service.get_library(lib.id))

    def test_open_library_creates_and_activates(self):
        """Abrir biblioteca em pasta nova deve criar e ativar."""
        lib = self.service.open_library(self.tmp_dir / "newlib")
        self.assertEqual(lib.name, "newlib")
        self.assertEqual(self.service.get_active_library().id, lib.id)
        self.assertEqual(len(self.service.list_libraries()), 1)

    def test_open_library_existing_path_reopens_without_duplicate(self):
        """Abrir biblioteca em caminho já cadastrado deve reabrir, não duplicar."""
        lib1 = self.service.create_library("Lib 1", self.tmp_dir / "lib1")
        lib2 = self.service.open_library(self.tmp_dir / "lib1")
        self.assertEqual(lib1.id, lib2.id)
        self.assertEqual(len(self.service.list_libraries()), 1)

    def test_open_library_normalizes_path(self):
        """Caminho com barra final ou '..' deve ser normalizado."""
        lib1 = self.service.create_library("Lib 1", self.tmp_dir / "lib1")
        lib2 = self.service.open_library(self.tmp_dir / "lib1" / ".." / "lib1")
        self.assertEqual(lib1.id, lib2.id)
        self.assertEqual(len(self.service.list_libraries()), 1)
