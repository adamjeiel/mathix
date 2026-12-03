# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for core domain services."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from mathix.core.models import (
    Folder,
    OrderingMode,
    Tag,
    TagColor,
)
from mathix.core.repositories import (
    JsonFolderRepository,
    JsonLibraryRepository,
    JsonNoteRepository,
    JsonTagRepository,
)
from mathix.core.services import (
    FolderService,
    LibraryService,
    NoteService,
    ServiceError,
    TagService,
)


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


class TestFolderService(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_foldersvc_test_"))
        self.lib_root = self.tmp_dir / "library"
        self.lib_root.mkdir()
        self.lib_id = uuid4()
        self.folder_repo = JsonFolderRepository(self.lib_root)
        self.tag_repo = JsonTagRepository(self.lib_root)
        self.service = FolderService(self.folder_repo, self.tag_repo)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_create_folder(self):
        """Create a root-level folder."""
        folder = self.service.create_folder(self.lib_id, "Notes")
        self.assertEqual(folder.name, "Notes")
        self.assertIsNone(folder.parent_id)

    def test_create_subfolder(self):
        """Create a subfolder."""
        parent = self.service.create_folder(self.lib_id, "Parent")
        child = self.service.create_folder(self.lib_id, "Child", parent_id=parent.id)
        self.assertEqual(child.parent_id, parent.id)

    def test_get_children(self):
        """Get direct children of a folder."""
        parent = self.service.create_folder(self.lib_id, "Parent")
        child1 = self.service.create_folder(self.lib_id, "Child 1", parent_id=parent.id)
        child2 = self.service.create_folder(self.lib_id, "Child 2", parent_id=parent.id)
        children = self.service.get_children(parent.id)
        self.assertEqual(len(children), 2)

    def test_rename_folder(self):
        """Rename a folder."""
        folder = self.service.create_folder(self.lib_id, "Old Name")
        updated = self.service.rename_folder(folder.id, "New Name")
        self.assertEqual(updated.name, "New Name")

    def test_move_folder(self):
        """Move folder to different parent."""
        parent1 = self.service.create_folder(self.lib_id, "Parent 1")
        parent2 = self.service.create_folder(self.lib_id, "Parent 2")
        child = self.service.create_folder(self.lib_id, "Child", parent_id=parent1.id)
        moved = self.service.move_folder(child.id, parent2.id)
        self.assertEqual(moved.parent_id, parent2.id)

    def test_move_folder_cycle_prevention(self):
        """Moving folder into its own descendant must raise."""
        parent = self.service.create_folder(self.lib_id, "Parent")
        child = self.service.create_folder(self.lib_id, "Child", parent_id=parent.id)
        grandchild = self.service.create_folder(self.lib_id, "Grandchild", parent_id=child.id)
        with self.assertRaises(ServiceError):
            self.service.move_folder(parent.id, grandchild.id)

    def test_set_folder_tags(self):
        """Assign tags to a folder."""
        tag1 = Tag.create("Important", TagColor.RED)
        tag2 = Tag.create("Work", TagColor.BLUE)
        self.tag_repo.add(tag1)
        self.tag_repo.add(tag2)
        folder = self.service.create_folder(self.lib_id, "Notes")
        updated = self.service.set_folder_tags(folder.id, [tag1.id, tag2.id])
        self.assertEqual(set(updated.tag_ids), {tag1.id, tag2.id})

    def test_set_folder_ordering_manual(self):
        """Set manual ordering for folder children."""
        parent = self.service.create_folder(self.lib_id, "Parent")
        child1 = self.service.create_folder(self.lib_id, "Child 1", parent_id=parent.id)
        child2 = self.service.create_folder(self.lib_id, "Child 2", parent_id=parent.id)
        self.service.set_folder_ordering(parent.id, OrderingMode.MANUAL, [child1.id, child2.id])
        # Verify by checking parent's metadata
        retrieved = self.folder_repo.get(parent.id)
        self.assertEqual(retrieved.ordering_mode, OrderingMode.MANUAL)
        self.assertEqual(retrieved.manual_order, (child1.id, child2.id))

    def test_set_folder_ordering_invalid_manual_raises(self):
        """Manual ordering with non-existent child must raise."""
        parent = self.service.create_folder(self.lib_id, "Parent")
        fake_child = uuid4()
        with self.assertRaises(ServiceError):
            self.service.set_folder_ordering(parent.id, OrderingMode.MANUAL, [fake_child])

    def test_delete_folder_empty(self):
        """Delete empty folder."""
        folder = self.service.create_folder(self.lib_id, "Empty")
        self.service.delete_folder(folder.id)
        self.assertIsNone(self.folder_repo.get(folder.id))

    def test_delete_folder_non_empty_raises(self):
        """Deleting non-empty folder must raise."""
        parent = self.service.create_folder(self.lib_id, "Parent")
        child = self.service.create_folder(self.lib_id, "Child", parent_id=parent.id)
        with self.assertRaises(ServiceError):
            self.service.delete_folder(parent.id)

    def test_get_folder_effective_color(self):
        """Compute folder color from tags."""
        tag1 = Tag.create("Red Tag", TagColor.RED)
        tag2 = Tag.create("Blue Tag", TagColor.BLUE)
        self.tag_repo.add(tag1)
        self.tag_repo.add(tag2)
        folder = self.service.create_folder(self.lib_id, "Notes")
        self.service.set_folder_tags(folder.id, [tag1.id])
        color = self.service.get_folder_effective_color(folder.id)
        self.assertEqual(color, TagColor.RED)
        # Two tags -> first color (UI handles split)
        self.service.set_folder_tags(folder.id, [tag1.id, tag2.id])
        color = self.service.get_folder_effective_color(folder.id)
        self.assertEqual(color, TagColor.RED)


class TestNoteService(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_notesvc_test_"))
        self.lib_root = self.tmp_dir / "library"
        self.lib_root.mkdir()
        self.lib_id = uuid4()
        self.folder_repo = JsonFolderRepository(self.lib_root)
        self.note_repo = JsonNoteRepository(self.lib_root)
        self.service = NoteService(self.note_repo, self.folder_repo)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_create_note(self):
        """Create a note in root."""
        note = self.service.create_note(self.lib_id, "My Note")
        self.assertEqual(note.title, "My Note")
        self.assertIsNone(note.folder_id)

    def test_create_note_in_folder(self):
        """Create a note in a folder."""
        folder = self.folder_repo.add(Folder.create(self.lib_id, "Folder"))
        note = self.service.create_note(self.lib_id, "Note", folder_id=folder.id)
        self.assertEqual(note.folder_id, folder.id)

    def test_create_note_invalid_folder_raises(self):
        """Creating note in non-existent folder must raise."""
        with self.assertRaises(ServiceError):
            self.service.create_note(self.lib_id, "Note", folder_id=uuid4())

    def test_rename_note(self):
        """Rename a note."""
        note = self.service.create_note(self.lib_id, "Old Title")
        updated = self.service.rename_note(note.id, "New Title")
        self.assertEqual(updated.title, "New Title")

    def test_move_note(self):
        """Move note to different folder."""
        folder1 = self.folder_repo.add(Folder.create(self.lib_id, "Folder 1"))
        folder2 = self.folder_repo.add(Folder.create(self.lib_id, "Folder 2"))
        note = self.service.create_note(self.lib_id, "Note", folder_id=folder1.id)
        moved = self.service.move_note(note.id, folder2.id)
        self.assertEqual(moved.folder_id, folder2.id)

    def test_toggle_favorite(self):
        """Toggle favorite status."""
        note = self.service.create_note(self.lib_id, "Note")
        self.assertFalse(note.is_favorite)
        updated = self.service.toggle_favorite(note.id)
        self.assertTrue(updated.is_favorite)
        updated2 = self.service.toggle_favorite(note.id)
        self.assertFalse(updated2.is_favorite)

    def test_delete_note(self):
        """Delete a note."""
        note = self.service.create_note(self.lib_id, "Note")
        self.service.delete_note(note.id)
        self.assertIsNone(self.note_repo.get(note.id))

    def test_search_notes(self):
        """Search notes by title."""
        self.service.create_note(self.lib_id, "Mathematics")
        self.service.create_note(self.lib_id, "Physics")
        self.service.create_note(self.lib_id, "Chemistry")
        results = self.service.search_notes(self.lib_id, "math")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].title, "Mathematics")


class TestTagService(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_tagsvc_test_"))
        self.lib_root = self.tmp_dir / "library"
        self.lib_root.mkdir()
        self.lib_id = uuid4()
        self.tag_repo = JsonTagRepository(self.lib_root)
        self.service = TagService(self.tag_repo)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_create_tag(self):
        """Create a new tag."""
        tag = self.service.create_tag(self.lib_id, "Important", TagColor.RED)
        self.assertEqual(tag.name, "Important")
        self.assertEqual(tag.color, TagColor.RED)

    def test_create_duplicate_tag_raises(self):
        """Creating tag with same name must raise."""
        self.service.create_tag(self.lib_id, "Important", TagColor.RED)
        with self.assertRaises(ServiceError):
            self.service.create_tag(self.lib_id, "Important", TagColor.BLUE)

    def test_list_tags(self):
        """List all tags."""
        self.service.create_tag(self.lib_id, "Tag 1", TagColor.RED)
        self.service.create_tag(self.lib_id, "Tag 2", TagColor.BLUE)
        tags = self.service.list_tags(self.lib_id)
        self.assertEqual(len(tags), 2)

    def test_rename_tag(self):
        """Rename a tag."""
        tag = self.service.create_tag(self.lib_id, "Old", TagColor.RED)
        updated = self.service.rename_tag(tag.id, "New")
        self.assertEqual(updated.name, "New")

    def test_recolor_tag(self):
        """Change tag color."""
        tag = self.service.create_tag(self.lib_id, "Tag", TagColor.RED)
        updated = self.service.recolor_tag(tag.id, TagColor.BLUE)
        self.assertEqual(updated.color, TagColor.BLUE)

    def test_delete_tag(self):
        """Delete a tag."""
        tag = self.service.create_tag(self.lib_id, "Tag", TagColor.RED)
        self.service.delete_tag(tag.id)
        self.assertIsNone(self.tag_repo.get(tag.id))
