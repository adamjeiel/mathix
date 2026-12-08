# SPDX-License-Identifier: GPL-3.0-only
"""Tests for create/rename/trash operations done directly on the disk."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from mathix.core.disk_ops import (
    create_folder,
    create_note,
    rename_entry,
    sanitize_name,
    trash_entry,
    unique_path,
)
from mathix.core.errors import NoteError


class DiskOpsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mathix_disk_ops_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "lib"
        self.root.mkdir()
        # A sibling folder outside the library, used to prove nothing escapes.
        self.outside = Path(self._tmp.name) / "outside"
        self.outside.mkdir()


class TestSanitizeAndUnique(DiskOpsTestCase):
    def test_trims_and_accepts_normal_names(self) -> None:
        self.assertEqual(sanitize_name("  Limites e Derivadas  "), "Limites e Derivadas")

    def test_rejects_bad_names(self) -> None:
        for bad in ("", "   ", "a/b", "a\\b", ".hidden", "..", "x" * 300):
            with self.subTest(bad=bad[:10]), self.assertRaises(NoteError):
                sanitize_name(bad)

    def test_unique_path_adds_numbers(self) -> None:
        first = unique_path(self.root, "Aula", ".md")
        self.assertEqual(first.name, "Aula.md")
        first.write_text("x")
        second = unique_path(self.root, "Aula", ".md")
        self.assertEqual(second.name, "Aula 2.md")
        second.write_text("x")
        self.assertEqual(unique_path(self.root, "Aula", ".md").name, "Aula 3.md")


class TestCreate(DiskOpsTestCase):
    def test_create_note_writes_heading(self) -> None:
        path = create_note(self.root, "Integrais", library_root=self.root)
        self.assertEqual(path, self.root / "Integrais.md")
        self.assertEqual(path.read_text(encoding="utf-8"), "# Integrais\n\n")

    def test_create_note_does_not_double_extension(self) -> None:
        path = create_note(self.root, "Aula.md", library_root=self.root)
        self.assertEqual(path.name, "Aula.md")

    def test_create_note_never_overwrites(self) -> None:
        (self.root / "Aula.md").write_text("precious", encoding="utf-8")
        path = create_note(self.root, "Aula", library_root=self.root)
        self.assertEqual(path.name, "Aula 2.md")
        self.assertEqual((self.root / "Aula.md").read_text(encoding="utf-8"), "precious")

    def test_create_note_in_subfolder(self) -> None:
        sub = create_folder(self.root, "Calculo", library_root=self.root)
        path = create_note(sub, "Limites", library_root=self.root)
        self.assertEqual(path.parent, sub)

    def test_create_outside_library_is_refused(self) -> None:
        with self.assertRaises(NoteError):
            create_note(self.outside, "Hack", library_root=self.root)
        self.assertEqual(list(self.outside.iterdir()), [])

    def test_create_folder_numbers_duplicates(self) -> None:
        create_folder(self.root, "Calculo", library_root=self.root)
        second = create_folder(self.root, "Calculo", library_root=self.root)
        self.assertEqual(second.name, "Calculo 2")


class TestRename(DiskOpsTestCase):
    def test_rename_note_keeps_extension(self) -> None:
        note = create_note(self.root, "Old", library_root=self.root)
        new = rename_entry(note, "New", library_root=self.root)
        self.assertEqual(new.name, "New.md")
        self.assertFalse(note.exists())
        self.assertTrue(new.exists())

    def test_rename_note_typed_with_extension(self) -> None:
        note = create_note(self.root, "Old", library_root=self.root)
        self.assertEqual(rename_entry(note, "New.md", library_root=self.root).name, "New.md")

    def test_rename_folder_moves_contents(self) -> None:
        folder = create_folder(self.root, "A", library_root=self.root)
        create_note(folder, "n", library_root=self.root)
        new = rename_entry(folder, "B", library_root=self.root)
        self.assertTrue((new / "n.md").exists())

    def test_rename_refuses_existing_name(self) -> None:
        a = create_note(self.root, "A", library_root=self.root)
        create_note(self.root, "B", library_root=self.root)
        with self.assertRaises(NoteError):
            rename_entry(a, "B", library_root=self.root)
        self.assertTrue(a.exists())

    def test_rename_to_same_name_is_a_noop(self) -> None:
        a = create_note(self.root, "A", library_root=self.root)
        self.assertEqual(rename_entry(a, "A", library_root=self.root), a)

    def test_cannot_rename_root_or_outside(self) -> None:
        with self.assertRaises(NoteError):
            rename_entry(self.root, "X", library_root=self.root)
        outside_file = self.outside / "f.md"
        outside_file.write_text("x")
        with self.assertRaises(NoteError):
            rename_entry(outside_file, "y", library_root=self.root)
        self.assertTrue(outside_file.exists())

    def test_dotdot_cannot_escape(self) -> None:
        sneaky = self.root / ".." / "outside" / "f.md"
        (self.outside / "f.md").write_text("x")
        with self.assertRaises(NoteError):
            rename_entry(sneaky, "y", library_root=self.root)


class TestTrash(DiskOpsTestCase):
    def test_calls_trasher_with_the_path(self) -> None:
        note = create_note(self.root, "Gone", library_root=self.root)
        calls: list[str] = []

        def fake_trasher(path: str) -> bool:
            calls.append(path)
            return True

        trash_entry(note, fake_trasher, library_root=self.root)
        self.assertEqual(calls, [str(note)])

    def test_failed_trash_raises_and_keeps_file(self) -> None:
        note = create_note(self.root, "Stay", library_root=self.root)
        with self.assertRaises(NoteError):
            trash_entry(note, lambda _path: False, library_root=self.root)
        self.assertTrue(note.exists())

    def test_cannot_trash_root_or_outside(self) -> None:
        with self.assertRaises(NoteError):
            trash_entry(self.root, lambda _p: True, library_root=self.root)
        with self.assertRaises(NoteError):
            trash_entry(self.outside, lambda _p: True, library_root=self.root)


if __name__ == "__main__":
    unittest.main()


class TestSaveConflictCopy(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_copy_is_written_next_to_the_note(self) -> None:
        from mathix.core.disk_ops import save_conflict_copy

        note = self.dir / "Limits.md"
        copy = save_conflict_copy(note, "my text", stamp="2026-12-04 100000")
        self.assertEqual(copy.parent, self.dir)
        self.assertEqual(copy.name, "Limits (conflict 2026-12-04 100000).md")
        self.assertEqual(copy.read_text(encoding="utf-8"), "my text")

    def test_existing_copy_is_never_overwritten(self) -> None:
        from mathix.core.disk_ops import save_conflict_copy

        note = self.dir / "Limits.md"
        first = save_conflict_copy(note, "one", stamp="s")
        second = save_conflict_copy(note, "two", stamp="s")
        self.assertNotEqual(first, second)
        self.assertEqual(first.read_text(encoding="utf-8"), "one")
