# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for filesystem repository implementations."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from mathix.core.models import (
    Folder,
    Library,
    Note,
    OrderingMode,
    Tag,
    TagColor,
)
from mathix.core.repositories import (
    JsonFolderRepository,
    JsonLibraryRepository,
    JsonNoteRepository,
    JsonTagRepository,
    RepositoryError,
)


class TestJsonLibraryRepository(unittest.TestCase):
    def setUp(self):
        # Create a unique temporary directory for each test method
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_librepo_test_"))
        self.registry = self.tmp_dir / "libraries.json"
        self.repo = JsonLibraryRepository(registry_path=self.registry)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_add_and_get_library(self):
        """Add and retrieve a library by ID."""
        repo = JsonLibraryRepository()
        lib = Library.create("Test Lib", self.tmp_dir / "lib1")
        repo.add(lib)
        retrieved = repo.get(lib.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "Test Lib")
        self.assertEqual(retrieved.root_path, lib.root_path)

    def test_get_by_path(self):
        """Retrieve library by root path."""
        repo = JsonLibraryRepository()
        lib = Library.create("Test", self.tmp_dir / "lib1")
        repo.add(lib)
        retrieved = repo.get_by_path(self.tmp_dir / "lib1")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.id, lib.id)

    def test_list_all(self):
        """List all registered libraries."""
        repo = JsonLibraryRepository()
        lib1 = Library.create("Lib 1", self.tmp_dir / "lib1")
        lib2 = Library.create("Lib 2", self.tmp_dir / "lib2")
        repo.add(lib1)
        repo.add(lib2)
        all_libs = repo.list_all()
        self.assertEqual(len(all_libs), 2)

    def test_update_library(self):
        """Update library metadata."""
        repo = JsonLibraryRepository()
        lib = Library.create("Old Name", self.tmp_dir / "lib1")
        repo.add(lib)
        # Library is frozen, so we create a new instance with updated name
        updated = Library(
            id=lib.id,
            name="New Name",
            root_path=lib.root_path,
            created_at=lib.created_at,
            updated_at=lib.updated_at,
        )
        repo.update(updated)
        retrieved = repo.get(lib.id)
        self.assertEqual(retrieved.name, "New Name")

    def test_remove_library(self):
        """Remove a library from registry."""
        repo = JsonLibraryRepository()
        lib = Library.create("Test", self.tmp_dir / "lib1")
        repo.add(lib)
        repo.remove(lib.id)
        self.assertIsNone(repo.get(lib.id))

    def test_active_library(self):
        """Set and get active library."""
        repo = JsonLibraryRepository()
        lib1 = Library.create("Lib 1", self.tmp_dir / "lib1")
        lib2 = Library.create("Lib 2", self.tmp_dir / "lib2")
        repo.add(lib1)
        repo.add(lib2)
        repo.set_active(lib1.id)
        active = repo.get_active()
        self.assertEqual(active.id, lib1.id)
        repo.set_active(lib2.id)
        active = repo.get_active()
        self.assertEqual(active.id, lib2.id)
        repo.set_active(None)
        self.assertIsNone(repo.get_active())

    def test_duplicate_path_raises(self):
        """Adding library with same path must raise."""
        repo = JsonLibraryRepository()
        lib1 = Library.create("Lib 1", self.tmp_dir / "lib1")
        repo.add(lib1)
        lib2 = Library.create("Lib 2", self.tmp_dir / "lib1")  # same path
        with self.assertRaises(RepositoryError):
            repo.add(lib2)


class TestJsonFolderRepository(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_folderrepo_test_"))
        self.lib_root = self.tmp_dir / "library"
        self.lib_root.mkdir()
        self.repo = JsonFolderRepository(self.lib_root)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_add_and_get_folder(self):
        """Add and retrieve a folder."""
        lib_id = uuid4()
        folder = Folder.create(lib_id, "Notes")
        self.repo.add(folder)
        retrieved = self.repo.get(folder.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "Notes")

    def test_get_children(self):
        """Retrieve direct children of a folder."""
        lib_id = uuid4()
        parent = Folder.create(lib_id, "Parent")
        child1 = Folder.create(lib_id, "Child 1", parent_id=parent.id)
        child2 = Folder.create(lib_id, "Child 2", parent_id=parent.id)
        other = Folder.create(lib_id, "Other")  # root level
        self.repo.add(parent)
        self.repo.add(child1)
        self.repo.add(child2)
        self.repo.add(other)
        children = self.repo.get_children(parent.id)
        self.assertEqual(len(children), 2)
        names = {c.name for c in children}
        self.assertEqual(names, {"Child 1", "Child 2"})

    def test_get_all_in_library(self):
        """Retrieve all folders in a library."""
        lib_id = uuid4()
        f1 = Folder.create(lib_id, "A")
        f2 = Folder.create(lib_id, "B")
        self.repo.add(f1)
        self.repo.add(f2)
        all_folders = self.repo.get_all_in_library(lib_id)
        self.assertEqual(len(all_folders), 2)

    def test_update_folder(self):
        """Update folder metadata."""
        lib_id = uuid4()
        folder = Folder.create(lib_id, "Old Name")
        self.repo.add(folder)
        updated = Folder(
            id=folder.id,
            library_id=folder.library_id,
            name="New Name",
            parent_id=folder.parent_id,
            tag_ids=folder.tag_ids,
            ordering_mode=folder.ordering_mode,
            manual_order=folder.manual_order,
            created_at=folder.created_at,
            updated_at=folder.updated_at,
        )
        self.repo.update(updated)
        retrieved = self.repo.get(folder.id)
        self.assertEqual(retrieved.name, "New Name")

    def test_remove_folder(self):
        """Remove a folder."""
        lib_id = uuid4()
        folder = Folder.create(lib_id, "Test")
        self.repo.add(folder)
        self.repo.remove(folder.id)
        self.assertIsNone(self.repo.get(folder.id))

    def test_set_ordering(self):
        """Set ordering mode for folder children."""
        lib_id = uuid4()
        parent = Folder.create(lib_id, "Parent")
        child1 = Folder.create(lib_id, "Child 1", parent_id=parent.id)
        child2 = Folder.create(lib_id, "Child 2", parent_id=parent.id)
        self.repo.add(parent)
        self.repo.add(child1)
        self.repo.add(child2)
        
        # Test folder ordering
        self.repo.set_ordering(parent.id, OrderingMode.MANUAL, [child1.id, child2.id])
        retrieved = self.repo.get(parent.id)
        self.assertEqual(retrieved.ordering_mode, OrderingMode.MANUAL)
        self.assertEqual(retrieved.manual_order, (child1.id, child2.id))
        
        # Test root ordering
        root_order_file = self.lib_root / ".mathix" / "root_ordering.json"
        self.repo.set_ordering(None, OrderingMode.MANUAL, [child1.id, child2.id])
        self.assertTrue(root_order_file.exists())


class TestJsonNoteRepository(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_noterepo_test_"))
        self.lib_root = self.tmp_dir / "library"
        self.lib_root.mkdir()
        self.repo = JsonNoteRepository(self.lib_root)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_add_and_get_note(self):
        """Add and retrieve a note."""
        lib_id = uuid4()
        note = Note.create(lib_id, "My Note")
        self.repo.add(note)
        retrieved = self.repo.get(note.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.title, "My Note")

    def test_get_by_path(self):
        """Retrieve note by relative path."""
        lib_id = uuid4()
        note = Note.create(lib_id, "Note", path=Path("folder/note.md"))
        self.repo.add(note)
        retrieved = self.repo.get_by_path(lib_id, Path("folder/note.md"))
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.id, note.id)

    def test_get_in_folder(self):
        """Retrieve notes in a specific folder."""
        lib_id = uuid4()
        folder_id = uuid4()
        note1 = Note.create(lib_id, "Note 1", folder_id=folder_id)
        note2 = Note.create(lib_id, "Note 2", folder_id=folder_id)
        note3 = Note.create(lib_id, "Note 3")  # root
        self.repo.add(note1)
        self.repo.add(note2)
        self.repo.add(note3)
        notes = self.repo.get_in_folder(folder_id)
        self.assertEqual(len(notes), 2)

    def test_search_by_title(self):
        """Search notes by title substring."""
        lib_id = uuid4()
        note1 = Note.create(lib_id, "Mathematics Notes")
        note2 = Note.create(lib_id, "Physics Notes")
        note3 = Note.create(lib_id, "Chemistry")
        self.repo.add(note1)
        self.repo.add(note2)
        self.repo.add(note3)
        results = self.repo.search_by_title(lib_id, "notes")
        self.assertEqual(len(results), 2)
        titles = {n.title for n in results}
        self.assertEqual(titles, {"Mathematics Notes", "Physics Notes"})


class TestJsonTagRepository(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_tagrepo_test_"))
        self.lib_root = self.tmp_dir / "library"
        self.lib_root.mkdir()
        self.repo = JsonTagRepository(self.lib_root)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_add_and_get_tag(self):
        """Add and retrieve a tag."""
        tag = Tag.create("Important", TagColor.RED)
        self.repo.add(tag)
        retrieved = self.repo.get(tag.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "Important")
        self.assertEqual(retrieved.color, TagColor.RED)

    def test_get_by_name(self):
        """Retrieve tag by name."""
        tag = Tag.create("Important", TagColor.RED)
        self.repo.add(tag)
        retrieved = self.repo.get_by_name(uuid4(), "Important")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.id, tag.id)

    def test_list_all(self):
        """List all tags."""
        tag1 = Tag.create("Tag 1", TagColor.RED)
        tag2 = Tag.create("Tag 2", TagColor.BLUE)
        self.repo.add(tag1)
        self.repo.add(tag2)
        all_tags = self.repo.list_all(uuid4())
        self.assertEqual(len(all_tags), 2)

    def test_update_tag(self):
        """Update tag name and color."""
        tag = Tag.create("Old", TagColor.RED)
        self.repo.add(tag)
        updated = Tag(id=tag.id, name="New", color=TagColor.BLUE)
        self.repo.update(updated)
        retrieved = self.repo.get(tag.id)
        self.assertEqual(retrieved.name, "New")
        self.assertEqual(retrieved.color, TagColor.BLUE)

    def test_remove_tag(self):
        """Remove a tag."""
        tag = Tag.create("Test", TagColor.RED)
        self.repo.add(tag)
        self.repo.remove(tag.id)
        self.assertIsNone(self.repo.get(tag.id))
