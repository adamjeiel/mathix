# SPDX-License-Identifier: GPL-3.0-only
"""Tests for automatic library backups (no Qt, nothing touches the real home)."""

from __future__ import annotations

import os
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

from mathix.platform.backup import (
    IMAGE_SUFFIXES,
    backup_dir_for,
    create_backup,
    iter_backup_files,
    iter_notes,
    list_backups,
    needs_backup,
    prune_backups,
    restore_backup,
    run_backup,
)


class BackupTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="mathix_backup_")
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.lib = base / "Calculo"
        (self.lib / "limites").mkdir(parents=True)
        (self.lib / ".mathix").mkdir()
        (self.lib / "a.md").write_text("# A", encoding="utf-8")
        (self.lib / "limites" / "b.md").write_text("# B", encoding="utf-8")
        (self.lib / "image.png").write_bytes(b"png")
        (self.lib / ".mathix" / "hidden.md").write_text("internal", encoding="utf-8")
        self.root = base / "backups"  # explicit: never ~/.mathix in tests
        self.dest = backup_dir_for(self.root, self.lib)

    def touch(self, path: Path, seconds_from_now: float) -> None:
        stamp = datetime.now().timestamp() + seconds_from_now
        os.utime(path, (stamp, stamp))


class TestCreate(BackupTestCase):
    def test_only_visible_notes_are_listed(self) -> None:
        names = [p.name for p in iter_notes(self.lib)]
        self.assertEqual(names, ["a.md", "b.md"])

    def test_zip_has_notes_with_relative_paths(self) -> None:
        zip_path = create_backup(self.lib, self.dest)
        self.assertIsNotNone(zip_path)
        with zipfile.ZipFile(zip_path) as archive:
            self.assertEqual(sorted(archive.namelist()), ["a.md", "image.png", "limites/b.md"])
            self.assertEqual(archive.read("a.md").decode(), "# A")

    def test_name_has_date_and_time(self) -> None:
        zip_path = create_backup(self.lib, self.dest, now=datetime(2026, 12, 4, 9, 30, 5))
        self.assertEqual(zip_path.name, "Calculo-2026-12-04_09-30-05.zip")

    def test_no_notes_means_no_backup(self) -> None:
        empty = Path(self._tmp.name) / "empty"
        empty.mkdir()
        self.assertIsNone(create_backup(empty, self.dest))
        self.assertEqual(list_backups(self.dest), [])

    def test_two_backups_in_the_same_second_do_not_collide(self) -> None:
        moment = datetime(2026, 12, 4, 9, 30, 5)
        first = create_backup(self.lib, self.dest, now=moment)
        second = create_backup(self.lib, self.dest, now=moment)
        self.assertNotEqual(first, second)
        self.assertEqual(len(list_backups(self.dest)), 2)

    def test_no_temp_files_left_behind(self) -> None:
        create_backup(self.lib, self.dest)
        self.assertEqual([p.name for p in self.dest.iterdir() if p.suffix == ".tmp"], [])

    def test_same_name_libraries_get_different_folders(self) -> None:
        other = Path(self._tmp.name) / "elsewhere" / "Calculo"
        other.mkdir(parents=True)
        self.assertNotEqual(backup_dir_for(self.root, self.lib), backup_dir_for(self.root, other))


class TestImages(BackupTestCase):
    def test_iter_notes_stays_notes_only(self) -> None:
        self.assertEqual([p.name for p in iter_notes(self.lib)], ["a.md", "b.md"])

    def test_hidden_folders_and_other_files_are_left_out(self) -> None:
        (self.lib / ".mathix" / "secret.png").write_bytes(b"x")
        (self.lib / "data.bin").write_bytes(b"x")
        names = [p.name for p in iter_backup_files(self.lib)]
        self.assertEqual(names, ["a.md", "image.png", "b.md"])

    def test_symlinked_image_outside_library_is_skipped(self) -> None:
        outside = Path(self._tmp.name) / "outside.png"
        outside.write_bytes(b"x")
        try:
            (self.lib / "link.png").symlink_to(outside)
        except OSError:
            self.skipTest("symlinks not available")
        self.assertNotIn("link.png", [p.name for p in iter_backup_files(self.lib)])

    def test_new_or_changed_image_triggers_a_backup(self) -> None:
        create_backup(self.lib, self.dest)
        self.assertFalse(needs_backup(self.lib, self.dest))
        (self.lib / "image.png").write_bytes(b"changed image")
        self.assertTrue(needs_backup(self.lib, self.dest))

    def test_suffix_list_matches_core(self) -> None:
        from mathix.core.attachments import IMAGE_SUFFIXES as CORE

        self.assertEqual(IMAGE_SUFFIXES, CORE)


class TestWhenToBackup(BackupTestCase):
    def test_first_backup_is_needed(self) -> None:
        self.assertTrue(needs_backup(self.lib, self.dest))

    def test_not_needed_when_nothing_changed(self) -> None:
        self.assertIsNotNone(run_backup(self.lib, self.root))  # first backup
        for backup in list_backups(self.dest):
            self.touch(backup, +100)  # backup is newer than every note
        self.assertFalse(needs_backup(self.lib, self.dest))
        self.assertIsNone(run_backup(self.lib, self.root))

    def test_needed_after_a_note_changes(self) -> None:
        created = create_backup(self.lib, self.dest)
        self.touch(created, -100)
        self.touch(self.lib / "a.md", +10)
        self.assertTrue(needs_backup(self.lib, self.dest))

    def test_force_backs_up_anyway(self) -> None:
        run_backup(self.lib, self.root)
        for backup in list_backups(self.dest):
            self.touch(backup, +100)
        self.assertIsNotNone(run_backup(self.lib, self.root, force=True))


class TestPrune(BackupTestCase):
    def test_keeps_only_the_newest(self) -> None:
        start = datetime(2026, 12, 4, 9, 0, 0)
        made = []
        for minute in range(5):
            path = create_backup(self.lib, self.dest, now=start + timedelta(minutes=minute))
            self.touch(path, minute)  # mtime order = creation order
            made.append(path)
        removed = prune_backups(self.dest, keep=3)
        self.assertEqual(removed, made[:2])
        self.assertEqual(list_backups(self.dest), made[2:])

    def test_run_backup_prunes(self) -> None:
        start = datetime(2026, 12, 4, 9, 0, 0)
        for minute in range(4):
            moment = start + timedelta(minutes=minute)
            run_backup(self.lib, self.root, keep=2, force=True, now=moment)
        self.assertEqual(len(list_backups(self.dest)), 2)


class TestRestore(BackupTestCase):
    def test_roundtrip(self) -> None:
        zip_path = create_backup(self.lib, self.dest)
        target = Path(self._tmp.name) / "restored"
        restored = restore_backup(zip_path, target)
        self.assertEqual(len(restored), 3)
        self.assertEqual((target / "image.png").read_bytes(), b"png")
        self.assertEqual((target / "limites" / "b.md").read_text(encoding="utf-8"), "# B")

    def test_refuses_non_empty_target(self) -> None:
        zip_path = create_backup(self.lib, self.dest)
        with self.assertRaises(FileExistsError):
            restore_backup(zip_path, self.lib)

    def test_rejects_paths_that_escape(self) -> None:
        evil = Path(self._tmp.name) / "evil.zip"
        with zipfile.ZipFile(evil, "w") as archive:
            archive.writestr("../escaped.md", "x")
        target = Path(self._tmp.name) / "safe"
        with self.assertRaises(ValueError):
            restore_backup(evil, target)
        self.assertFalse((Path(self._tmp.name) / "escaped.md").exists())


if __name__ == "__main__":
    unittest.main()
