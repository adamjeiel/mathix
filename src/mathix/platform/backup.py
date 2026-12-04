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
import os
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Optional

NOTE_SUFFIX = ".md"
DEFAULT_KEEP = 10
DEFAULT_INTERVAL_MINUTES = 10


def default_backup_root() -> Path:
    """``~/.mathix/backups``: where all libraries' backups are stored by default."""
    return Path.home() / ".mathix" / "backups"


def backup_dir_for(backup_root: Path, library_root: Path) -> Path:
    """Folder holding the backups of one library.

    The folder name is the library name plus a short fingerprint of its full
    path, so two different libraries called "Notes" never mix their backups.
    """
    resolved = library_root.resolve()
    fingerprint = hashlib.sha1(str(resolved).encode("utf-8")).hexdigest()[:8]  # noqa: S324
    return backup_root / f"{resolved.name or 'library'}-{fingerprint}"


def iter_notes(library_root: Path) -> list[Path]:
    """All ``.md`` files in the library, skipping hidden folders such as ``.mathix``."""
    notes = []
    for path in library_root.rglob(f"*{NOTE_SUFFIX}"):
        relative = path.relative_to(library_root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        if path.is_file():
            notes.append(path)
    return sorted(notes)


def list_backups(dest_dir: Path) -> list[Path]:
    """Existing backups, oldest first."""
    if not dest_dir.is_dir():
        return []
    return sorted(dest_dir.glob("*.zip"), key=lambda p: (p.stat().st_mtime, p.name))


def needs_backup(library_root: Path, dest_dir: Path) -> bool:
    """True if some note changed after the newest backup (or there is none yet)."""
    notes = iter_notes(library_root)
    if not notes:
        return False
    backups = list_backups(dest_dir)
    if not backups:
        return True
    newest_backup = backups[-1].stat().st_mtime
    return max(note.stat().st_mtime for note in notes) > newest_backup


def create_backup(
    library_root: Path, dest_dir: Path, *, now: Optional[datetime] = None
) -> Optional[Path]:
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
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as archive:
            for note in notes:
                archive.write(note, note.relative_to(library_root).as_posix())
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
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
    now: Optional[datetime] = None,
) -> Optional[Path]:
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
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(archive.read(name))
            restored.append(destination)
    return restored
