# SPDX-License-Identifier: GPL-3.0-only
"""Tests for moving notes and folders (sidebar drag and drop) and keeping image links valid."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from mathix.core.attachments import relink_images_after_move
from mathix.core.disk_ops import move_entry
from mathix.core.errors import NoteError


class MoveTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mathix_move_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "lib"
        self.root.mkdir()
        self.outside = Path(self._tmp.name) / "outside"
        self.outside.mkdir()
        self.algebra = self.root / "Algebra"
        self.algebra.mkdir()
        self.note = self.root / "Aula.md"
        self.note.write_text("# Aula\n", encoding="utf-8")


class TestMoveEntry(MoveTestCase):
    def test_moves_a_note_into_a_folder(self) -> None:
        new = move_entry(self.note, self.algebra, library_root=self.root)
        self.assertEqual(new, self.algebra / "Aula.md")
        self.assertTrue(new.is_file())
        self.assertFalse(self.note.exists())

    def test_moves_a_folder_with_its_content(self) -> None:
        inner = self.root / "Calculo"
        inner.mkdir()
        (inner / "limites.md").write_text("x", encoding="utf-8")
        new = move_entry(inner, self.algebra, library_root=self.root)
        self.assertEqual(new, self.algebra / "Calculo")
        self.assertTrue((new / "limites.md").is_file())

    def test_moves_back_to_the_library_root(self) -> None:
        inside = move_entry(self.note, self.algebra, library_root=self.root)
        back = move_entry(inside, self.root, library_root=self.root)
        self.assertEqual(back, self.root / "Aula.md")

    def test_dropping_on_the_same_folder_changes_nothing(self) -> None:
        self.assertEqual(move_entry(self.note, self.root, library_root=self.root), self.note)
        self.assertTrue(self.note.is_file())

    def test_never_overwrites(self) -> None:
        (self.algebra / "Aula.md").write_text("other", encoding="utf-8")
        with self.assertRaises(NoteError):
            move_entry(self.note, self.algebra, library_root=self.root)
        self.assertEqual((self.algebra / "Aula.md").read_text(encoding="utf-8"), "other")
        self.assertTrue(self.note.is_file())

    def test_folder_cannot_go_into_itself_or_a_child(self) -> None:
        child = self.algebra / "Sub"
        child.mkdir()
        for destination in (self.algebra, child):
            with self.subTest(destination=destination.name), self.assertRaises(NoteError):
                move_entry(self.algebra, destination, library_root=self.root)
        self.assertTrue(child.is_dir())

    def test_refuses_anything_outside_the_library(self) -> None:
        stranger = self.outside / "x.md"
        stranger.write_text("x", encoding="utf-8")
        with self.assertRaises(NoteError):
            move_entry(stranger, self.algebra, library_root=self.root)
        with self.assertRaises(NoteError):
            move_entry(self.note, self.outside, library_root=self.root)
        self.assertTrue(self.note.is_file())

    def test_the_library_root_cannot_be_moved(self) -> None:
        with self.assertRaises(NoteError):
            move_entry(self.root, self.algebra, library_root=self.root)

    def test_destination_must_be_a_folder(self) -> None:
        with self.assertRaises(NoteError):
            move_entry(self.algebra, self.note, library_root=self.root)


class TestRelinkImages(MoveTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.images = self.root / "Anexos"
        self.images.mkdir()
        (self.images / "a.png").write_bytes(b"png")

    def _move(self, note: Path, destination: Path) -> Path:
        new = move_entry(note, destination, library_root=self.root)
        relink_images_after_move(note, new, self.root)
        return new

    def test_note_moved_one_level_down_keeps_its_image(self) -> None:
        self.note.write_text("![](Anexos/a.png)\ntext\n", encoding="utf-8")
        new = self._move(self.note, self.algebra)
        self.assertEqual(new.read_text(encoding="utf-8"), "![](../Anexos/a.png)\ntext\n")

    def test_note_moved_back_up_gets_the_short_link_again(self) -> None:
        nested = self.algebra / "Prova.md"
        nested.write_text("![x](../Anexos/a.png)", encoding="utf-8")
        new = self._move(nested, self.root)
        self.assertEqual(new.read_text(encoding="utf-8"), "![x](Anexos/a.png)")

    def test_folder_of_notes_is_relinked(self) -> None:
        folder = self.root / "Calculo"
        folder.mkdir()
        (folder / "n.md").write_text("![](../Anexos/a.png)", encoding="utf-8")
        new = move_entry(folder, self.algebra, library_root=self.root)
        self.assertEqual(relink_images_after_move(folder, new, self.root), 1)
        self.assertEqual((new / "n.md").read_text(encoding="utf-8"), "![](../../Anexos/a.png)")

    def test_other_text_and_foreign_links_are_left_alone(self) -> None:
        body = (
            "![web](https://example.com/a.png)\n"
            "![gone](Anexos/missing.png)\n"
            '![titled](Anexos/a.png "title")\n'
            "```\n![](Anexos/a.png)\n```\n"
            "plain $x^2$ text\n"
        )
        self.note.write_text(body, encoding="utf-8")
        new = self._move(self.note, self.algebra)
        self.assertEqual(new.read_text(encoding="utf-8"), body)

    def test_note_without_images_is_not_rewritten(self) -> None:
        self.note.write_text("# Aula\n", encoding="utf-8")
        new = move_entry(self.note, self.algebra, library_root=self.root)
        self.assertEqual(relink_images_after_move(self.note, new, self.root), 0)

    def test_spaces_in_names_stay_encoded(self) -> None:
        (self.images / "my pic.png").write_bytes(b"png")
        self.note.write_text("![](Anexos/my%20pic.png)", encoding="utf-8")
        new = self._move(self.note, self.algebra)
        self.assertEqual(new.read_text(encoding="utf-8"), "![](../Anexos/my%20pic.png)")


if __name__ == "__main__":
    unittest.main()
