# SPDX-License-Identifier: GPL-3.0-only
"""Backup edge cases from the audit (2.1 to 2.5 and 2.7). No Qt, nothing touches the real home."""

from __future__ import annotations

import os
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

from mathix.platform import backup, paths
from mathix.platform.backup import (
    BackupFailureTracker,
    backup_dir_for,
    create_backup,
    iter_notes,
    needs_backup,
    restore_backup,
    run_backup,
    run_backup_safely,
)


@pytest.fixture
def lib(tmp_path: Path) -> Path:
    root = tmp_path / "Calculo"
    root.mkdir()
    (root / "a.md").write_text("# A", encoding="utf-8")
    return root


def test_2_1_note_with_a_1970_date_can_be_backed_up(lib: Path, tmp_path: Path) -> None:
    os.utime(lib / "a.md", (0, 0))
    dest = backup_dir_for(tmp_path / "backups", lib)
    created = create_backup(lib, dest)
    assert created is not None
    with zipfile.ZipFile(created) as archive:
        assert archive.read("a.md") == b"# A"


def test_2_2_new_note_with_an_old_date_triggers_a_backup(lib: Path, tmp_path: Path) -> None:
    root = tmp_path / "backups"
    dest = backup_dir_for(root, lib)
    assert run_backup(lib, root) is not None
    assert needs_backup(lib, dest) is False
    new = lib / "copied-from-elsewhere.md"
    new.write_text("# old file, copied in", encoding="utf-8")
    yesterday = datetime.now().timestamp() - 86400
    os.utime(new, (yesterday, yesterday))  # older than the backup, but new to the library
    assert needs_backup(lib, dest) is True


def test_2_2_deleted_note_triggers_a_backup(lib: Path, tmp_path: Path) -> None:
    (lib / "b.md").write_text("b", encoding="utf-8")
    root = tmp_path / "backups"
    dest = backup_dir_for(root, lib)
    run_backup(lib, root)
    (lib / "b.md").unlink()
    assert needs_backup(lib, dest) is True


def test_2_2_changed_content_with_same_size_and_restored_mtime_is_not_missed_by_size_or_time(
    lib: Path, tmp_path: Path
) -> None:
    root = tmp_path / "backups"
    dest = backup_dir_for(root, lib)
    run_backup(lib, root)
    stat = (lib / "a.md").stat()
    (lib / "a.md").write_text("# B", encoding="utf-8")  # same size
    os.utime(lib / "a.md", ns=(stat.st_atime_ns, stat.st_mtime_ns + 1))
    assert needs_backup(lib, dest) is True


def test_2_2_unchanged_library_does_not_need_a_backup(lib: Path, tmp_path: Path) -> None:
    root = tmp_path / "backups"
    dest = backup_dir_for(root, lib)
    run_backup(lib, root)
    assert needs_backup(lib, dest) is False
    assert run_backup(lib, root) is None


def test_2_2_missing_manifest_means_backup_is_needed(lib: Path, tmp_path: Path) -> None:
    root = tmp_path / "backups"
    dest = backup_dir_for(root, lib)
    run_backup(lib, root)
    for manifest in dest.glob("*.json"):
        manifest.unlink()
    assert needs_backup(lib, dest) is True


def test_2_2_corrupt_manifest_means_backup_is_needed(lib: Path, tmp_path: Path) -> None:
    root = tmp_path / "backups"
    dest = backup_dir_for(root, lib)
    run_backup(lib, root)
    for manifest in dest.glob("*.json"):
        manifest.write_text("{not json", encoding="utf-8")
    assert needs_backup(lib, dest) is True


def test_2_3_symlink_to_a_file_outside_the_library_is_ignored(lib: Path, tmp_path: Path) -> None:
    secret = tmp_path / "secret.md"
    secret.write_text("private", encoding="utf-8")
    (lib / "link.md").symlink_to(secret)
    assert [p.name for p in iter_notes(lib)] == ["a.md"]
    created = create_backup(lib, tmp_path / "dest")
    assert created is not None
    with zipfile.ZipFile(created) as archive:
        assert archive.namelist() == ["a.md"]


def test_2_3_symlink_to_a_note_inside_the_library_is_kept(lib: Path) -> None:
    (lib / "sub").mkdir()
    (lib / "sub" / "real.md").write_text("x", encoding="utf-8")
    (lib / "alias.md").symlink_to(lib / "sub" / "real.md")
    assert sorted(p.name for p in iter_notes(lib)) == ["a.md", "alias.md", "real.md"]


def test_2_3_broken_symlink_is_ignored(lib: Path) -> None:
    (lib / "dead.md").symlink_to(lib / "nowhere.md")
    assert [p.name for p in iter_notes(lib)] == ["a.md"]


def test_2_5_restore_accepts_directory_entries(tmp_path: Path) -> None:
    archive_path = tmp_path / "with-dirs.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("folder/", "")
        archive.writestr("folder/note.md", "# hi")
        archive.writestr("empty/", "")
    target = tmp_path / "restored"
    restored = restore_backup(archive_path, target)
    assert (target / "folder" / "note.md").read_text(encoding="utf-8") == "# hi"
    assert (target / "empty").is_dir()
    assert restored == [target.resolve() / "folder" / "note.md"] or len(restored) == 1


def test_2_5_restore_still_rejects_unsafe_paths(tmp_path: Path) -> None:
    archive_path = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("../escape.md", "x")
    with pytest.raises(ValueError, match="Unsafe"):
        restore_backup(archive_path, tmp_path / "restored")


def test_2_5_fingerprint_is_not_a_security_use_of_sha1(
    lib: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, object] = {}
    real = backup.hashlib.sha1

    def spy(data: bytes = b"", **kwargs: object) -> object:
        seen.update(kwargs)
        return real(data, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(backup.hashlib, "sha1", spy)
    backup_dir_for(tmp_path, lib)
    assert seen.get("usedforsecurity") is False


def test_2_7_one_default_backup_folder(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    assert backup.default_backup_root() == tmp_path / ".mathix" / "backups"
    assert paths.default_backup_dir() == backup.default_backup_root()


def test_run_backup_safely_reports_an_error_instead_of_raising(lib: Path, tmp_path: Path) -> None:
    blocker = tmp_path / "not-a-folder"
    blocker.write_text("file in the way", encoding="utf-8")
    outcome = run_backup_safely(lib, blocker, keep=3)
    assert outcome.ok is False
    assert outcome.error


def test_run_backup_safely_ok_when_nothing_changed(lib: Path, tmp_path: Path) -> None:
    root = tmp_path / "b"
    assert run_backup_safely(lib, root, keep=3).created is not None
    again = run_backup_safely(lib, root, keep=3)
    assert again.ok is True
    assert again.created is None


def test_2_4_warning_only_after_consecutive_failures() -> None:
    tracker = BackupFailureTracker(threshold=2)
    assert tracker.record(ok=False) is False  # one failure: not yet
    assert tracker.record(ok=False) is True  # second in a row: warn
    assert tracker.failing is True
    assert tracker.record(ok=True) is False  # recovered
    assert tracker.failing is False
    tracker.record(ok=False)
    tracker.record(ok=True)
    assert tracker.record(ok=False) is False  # the streak was broken
