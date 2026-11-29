# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for core domain models."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from uuid import UUID, uuid4

from mathix.core.models import (
    Folder,
    Library,
    Note,
    OrderingMode,
    Tag,
    TagColor,
)


class TestTag(unittest.TestCase):
    def test_create_tag(self):
        """Tag.create must generate a UUID and store name/color."""
        tag = Tag.create("Important", TagColor.RED)
        self.assertIsInstance(tag.id, UUID)
        self.assertEqual(tag.name, "Important")
        self.assertEqual(tag.color, TagColor.RED)

    def test_tag_default_color(self):
        """Tag.create must default to NONE color."""
        tag = Tag.create("No Color")
        self.assertEqual(tag.color, TagColor.NONE)

    def test_tag_hex_property(self):
        """TagColor.hex must return the hex string."""
        self.assertEqual(TagColor.RED.hex, "#E53935")
        self.assertEqual(TagColor.NONE.hex, "#000000")


class TestLibrary(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_lib_test_"))

    def tearDown(self):
        import shutil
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


class TestFolder(unittest.TestCase):
    def test_create_folder(self):
        """Folder.create must generate UUID, set library_id, parent_id, timestamps."""
        lib_id = uuid4()
        folder = Folder.create(lib_id, "Notes", parent_id=None)
        self.assertIsInstance(folder.id, UUID)
        self.assertEqual(folder.library_id, lib_id)
        self.assertEqual(folder.name, "Notes")
        self.assertIsNone(folder.parent_id)
        self.assertEqual(folder.tag_ids, ())
        self.assertEqual(folder.ordering_mode, OrderingMode.ALPHABETICAL)
        self.assertEqual(folder.manual_order, ())

    def test_create_subfolder(self):
        """Folder.create must accept parent_id for subfolders."""
        lib_id = uuid4()
        parent_id = uuid4()
        folder = Folder.create(lib_id, "Subfolder", parent_id=parent_id)
        self.assertEqual(folder.parent_id, parent_id)

    def test_with_tags(self):
        """with_tags must return new folder with updated tag_ids and timestamp."""
        lib_id = uuid4()
        folder = Folder.create(lib_id, "Test")
        tag1 = uuid4()
        tag2 = uuid4()
        updated = folder.with_tags([tag1, tag2])
        self.assertEqual(updated.tag_ids, (tag1, tag2))
        self.assertNotEqual(updated.updated_at, folder.updated_at)
        # Original unchanged
        self.assertEqual(folder.tag_ids, ())

    def test_with_ordering_manual(self):
        """with_ordering must set mode and manual_order."""
        lib_id = uuid4()
        folder = Folder.create(lib_id, "Test")
        child1 = uuid4()
        child2 = uuid4()
        updated = folder.with_ordering(OrderingMode.MANUAL, [child1, child2])
        self.assertEqual(updated.ordering_mode, OrderingMode.MANUAL)
        self.assertEqual(updated.manual_order, (child1, child2))

    def test_with_ordering_non_manual_clears_manual_order(self):
        """with_ordering for non-manual must clear manual_order."""
        lib_id = uuid4()
        folder = Folder.create(lib_id, "Test")
        # First set manual
        folder = folder.with_ordering(OrderingMode.MANUAL, [uuid4()])
        # Then switch to alphabetical
        updated = folder.with_ordering(OrderingMode.ALPHABETICAL)
        self.assertEqual(updated.ordering_mode, OrderingMode.ALPHABETICAL)
        self.assertEqual(updated.manual_order, ())


class TestNote(unittest.TestCase):
    def test_create_note(self):
        """Note.create must generate UUID, set title, default path."""
        lib_id = uuid4()
        note = Note.create(lib_id, "My Note")
        self.assertIsInstance(note.id, UUID)
        self.assertEqual(note.library_id, lib_id)
        self.assertEqual(note.title, "My Note")
        self.assertEqual(note.path.name, "My Note.md")
        self.assertFalse(note.is_favorite)

    def test_create_note_with_folder(self):
        """Note.create must accept folder_id."""
        lib_id = uuid4()
        folder_id = uuid4()
        note = Note.create(lib_id, "Note", folder_id=folder_id)
        self.assertEqual(note.folder_id, folder_id)

    def test_create_note_custom_path(self):
        """Note.create must accept custom path."""
        lib_id = uuid4()
        note = Note.create(lib_id, "Note", path=Path("custom/path.md"))
        self.assertEqual(note.path, Path("custom/path.md"))

    def test_with_title(self):
        """with_title must return new note with updated title and timestamp."""
        lib_id = uuid4()
        note = Note.create(lib_id, "Old Title")
        updated = note.with_title("New Title")
        self.assertEqual(updated.title, "New Title")
        self.assertNotEqual(updated.updated_at, note.updated_at)

    def test_with_folder(self):
        """with_folder must return new note with updated folder_id."""
        lib_id = uuid4()
        note = Note.create(lib_id, "Note")
        new_folder = uuid4()
        updated = note.with_folder(new_folder)
        self.assertEqual(updated.folder_id, new_folder)

    def test_toggle_favorite(self):
        """toggle_favorite must flip is_favorite and update timestamp."""
        lib_id = uuid4()
        note = Note.create(lib_id, "Note")
        self.assertFalse(note.is_favorite)
        updated = note.toggle_favorite()
        self.assertTrue(updated.is_favorite)
        updated2 = updated.toggle_favorite()
        self.assertFalse(updated2.is_favorite)


class TestOrderingMode(unittest.TestCase):
    def test_values(self):
        self.assertEqual(OrderingMode.ALPHABETICAL.value, "alphabetical")
        self.assertEqual(OrderingMode.LAST_MODIFIED.value, "last_modified")
        self.assertEqual(OrderingMode.MANUAL.value, "manual")


class TestTagColor(unittest.TestCase):
    def test_all_colors_have_hex(self):
        for color in TagColor:
            self.assertTrue(color.hex.startswith("#"))
            self.assertEqual(len(color.hex), 7)
