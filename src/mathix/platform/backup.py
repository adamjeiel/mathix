# SPDX-License-Identifier: GPL-3.0-only
"""Automatic backups of a library's notes.

A backup is one ``.zip`` with every ``.md`` note of the library (relative
paths kept), named with the date and time. Backups live OUTSIDE the library,
by default in ``~/.mathix/backups/<library>/``, so they never show up in the
notes tree and are not lost if the library folder is deleted.

This module has no Qt code. The app calls ``run_backup`` from a timer and when
it closes. Only the newest ``keep`` backups are kept.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from mathix.platform.logging import get_logger
from mathix.platform.paths import default_backup_dir

NOTE_SUFFIX = ".md"
DEFAULT_KEEP = 10
DEFAULT_INTERVAL_MINUTES = 10
MANIFEST_NAME = "manifest.json"  # what the newest backup contained (not a .zip)


def default_backup_root() -> Path:
    """``~/.mathix/backups``: where all libraries' backups are stored by default."""
    return default_backup_dir()


def backup_dir_for(backup_root: Path, library_root: Path) -> Path:
    """Folder holding the backups of one library.

    The folder name is the library name plus a short fingerprint of its full
    path, so two different libraries called "Notes" never mix their backups.
    """
    resolved = library_root.resolve()
    fingerprint = hashlib.sha1(str(resolved).encode("utf-8"), usedforsecurity=False).hexdigest()[:8]
    return backup_root / f"{resolved.name or 'library'}-{fingerprint}"


def iter_notes(library_root: Path) -> list[Path]:
    """All ``.md`` files in the library, skipping hidden folders such as ``.mathix``.

    A symlink whose target is outside the library (or does not exist) is skipped, so a
    backup never copies files that are not part of the notes (for example ``~/.ssh``).
    """
    real_root = library_root.resolve()
    notes = []
    for path in library_root.rglob(f"*{NOTE_SUFFIX}"):
        relative = path.relative_to(library_root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        if path.is_symlink():
            try:
                target = path.resolve(strict=True)
            except OSError:
                continue
            if real_root not in target.parents:
                continue
        if path.is_file():
            notes.append(path)
    return sorted(notes)


def _snapshot(library_root: Path, notes: list[Path]) -> dict[str, list[int]]:
    """Path, size and modification time (ns) of every note, to compare with the next run."""
    snapshot: dict[str, list[int]] = {}
    for note in notes:
        info = note.stat()
        snapshot[note.relative_to(library_root).as_posix()] = [info.st_size, info.st_mtime_ns]
    return snapshot


def _write_manifest(dest_dir: Path, snapshot: dict[str, list[int]]) -> None:
    manifest = dest_dir / MANIFEST_NAME
    temp = manifest.with_name(manifest.name + ".tmp")
    try:
        temp.write_text(json.dumps(snapshot, sort_keys=True), encoding="utf-8")
        temp.replace(manifest)
    finally:
        temp.unlink(missing_ok=True)


def _read_manifest(dest_dir: Path) -> dict[str, list[int]] | None:
    try:
        data = json.loads((dest_dir / MANIFEST_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def list_backups(dest_dir: Path) -> list[Path]:
    """Existing backups, oldest first."""
    if not dest_dir.is_dir():
        return []
    return sorted(dest_dir.glob("*.zip"), key=lambda p: (p.stat().st_mtime, p.name))


def needs_backup(library_root: Path, dest_dir: Path) -> bool:
    """True if the notes differ from what the newest backup contained.

    Compares path, size and modification time of every note with the manifest saved
    by the last backup. This notices new notes (even with an old date), deleted notes
    and edits. Without a readable manifest, a backup is taken to be safe.
    """
    notes = iter_notes(library_root)
    if not notes:
        return False
    if not list_backups(dest_dir):
        return True
    return _read_manifest(dest_dir) != _snapshot(library_root, notes)


def create_backup(
    library_root: Path, dest_dir: Path, *, now: datetime | None = None
) -> Path | None:
    """Zip every note of the library into ``dest_dir``. Returns None if there are none."""
    notes = iter_notes(library_root)
    if not notes:
        return None
    stamp = (now or datetime.now()).strftime("%Y-%m-%d_%H-%M-%S")
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / f"{library_root.resolve().name or 'library'}-{stamp}.zip"
    counter = 2
    while target.exists():  # two backups within the same second
        target = target.with_name(f"{target.stem.split('~')[0]}~{counter}.zip")
        counter += 1
    # Write to a temporary file first: a half-written zip must never look like a backup.
    temp = target.with_name(target.name + ".tmp")
    try:
        # strict_timestamps=False: zip cannot store dates before 1980; clamp, do not fail.
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as archive:
            for note in notes:
                archive.write(note, note.relative_to(library_root).as_posix())
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    _write_manifest(dest_dir, _snapshot(library_root, notes))
    return target


def prune_backups(dest_dir: Path, keep: int = DEFAULT_KEEP) -> list[Path]:
    """Delete the oldest backups, keeping the newest ``keep``. Returns what was deleted."""
    backups = list_backups(dest_dir)
    surplus = backups[:-keep] if keep > 0 else backups
    for old in surplus:
        old.unlink(missing_ok=True)
    return surplus


def run_backup(
    library_root: Path,
    backup_root: Path,
    *,
    keep: int = DEFAULT_KEEP,
    force: bool = False,
    now: datetime | None = None,
) -> Path | None:
    """Back up the library if anything changed since the last backup.

    Returns the new backup, or None when there was nothing to do.
    """
    dest_dir = backup_dir_for(backup_root, library_root)
    if not force and not needs_backup(library_root, dest_dir):
        return None
    created = create_backup(library_root, dest_dir, now=now)
    if created is not None:
        prune_backups(dest_dir, keep)
    return created


def restore_backup(backup_zip: Path, target_dir: Path) -> list[Path]:
    """Extract a backup into ``target_dir`` (a new or empty folder). Never overwrites.

    Returns the restored files. Entries that would land outside ``target_dir``
    (e.g. ``../x.md``) are rejected.
    """
    if target_dir.exists() and any(target_dir.iterdir()):
        raise FileExistsError(f"{target_dir} is not empty; restore into a new folder.")
    target_root = target_dir.resolve()
    restored: list[Path] = []
    with zipfile.ZipFile(backup_zip) as archive:
        names = archive.namelist()
        for name in names:
            destination = (target_root / name).resolve()
            if target_root not in destination.parents:
                raise ValueError(f"Unsafe path in backup: {name}")
        for name in names:
            destination = target_root / name
            if name.endswith("/"):  # a folder entry: create it, there is nothing to write
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(archive.read(name))
            restored.append(destination)
    return restored


@dataclass(frozen=True, slots=True)
class BackupOutcome:
    """Result of one automatic backup: the new file, or the reason it failed."""

    created: Path | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def run_backup_safely(library_root: Path, backup_root: Path, *, keep: int) -> BackupOutcome:
    """Like ``run_backup`` but never raises: errors are logged and returned.

    Meant to run in a worker thread, where an exception has nobody to catch it.
    """
    try:
        return BackupOutcome(created=run_backup(library_root, backup_root, keep=keep))
    except Exception as exc:  # a failed backup must never disturb writing notes
        get_logger(__name__).exception("Automatic backup failed")
        return BackupOutcome(error=str(exc) or type(exc).__name__)


class BackupFailureTracker:
    """Counts consecutive failures so the app warns only when a problem persists."""

    def __init__(self, threshold: int = 2) -> None:
        self._threshold = threshold
        self._streak = 0

    @property
    def failing(self) -> bool:
        return self._streak >= self._threshold

    def record(self, *, ok: bool) -> bool:
        """Register one result; returns True while the warning should be shown."""
        self._streak = 0 if ok else self._streak + 1
        return self.failing
