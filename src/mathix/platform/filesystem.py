# SPDX-License-Identifier: GPL-3.0-only
"""Filesystem helpers for Mathix.

This module provides small, well-tested utilities for common filesystem
operations used by higher layers (repositories, backup service, etc.). All
functions are pure wrappers around the standard library with explicit error
handling and safety checks (e.g., no symlink following, path traversal
prevention).
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Iterable


class FilesystemError(OSError):
    """Base exception for filesystem helper failures."""


def ensure_dir(path: Path) -> None:
    """Create a directory (and parents) if it does not exist.

    Args:
        path: Directory to create.

    Raises:
        FilesystemError: If the path exists as a file or cannot be created.
    """

    try:
        path.mkdir(parents=True, exist_ok=True)
    except FileExistsError:
        # A file with the same name already exists.
        raise FilesystemError(f"path exists and is not a directory: {path}") from None
    except OSError as exc:
        raise FilesystemError(str(exc)) from exc


def safe_copy_file(src: Path, dst: Path, *, follow_symlinks: bool = False) -> None:
    """Copy a file atomically to the destination.

    The copy is performed by writing to a temporary file next to the destination
    and then atomically replacing it, so the destination is never left in a
    partial state.

    Args:
        src: Source file path.
        dst: Destination file path.
        follow_symlinks: If False (default), refuse to copy when ``src`` is a
            symlink. If True, copy the target of the symlink.

    Raises:
        FilesystemError: If the source does not exist, is a directory, or the
            copy fails.
    """

    if not src.exists():
        raise FilesystemError(f"source does not exist: {src}")
    if src.is_dir():
        raise FilesystemError(f"source is a directory: {src}")
    if src.is_symlink() and not follow_symlinks:
        raise FilesystemError(f"refusing to copy symlink: {src}")

    # Ensure destination directory exists.
    ensure_dir(dst.parent)

    # Read source content.
    try:
        data = src.read_bytes()
    except OSError as exc:
        raise FilesystemError(f"failed to read source: {exc}") from exc

    # Write atomically using the same logic as atomic_write.
    from mathix.platform.atomic_write import atomic_write_bytes
    try:
        atomic_write_bytes(dst, data)
    except Exception as exc:
        raise FilesystemError(f"atomic write failed: {exc}") from exc


def safe_copy_tree(src: Path, dst: Path) -> None:
    """Recursively copy a directory tree.

    This is a thin wrapper around ``shutil.copytree`` with a safety check that
    refuses to copy if the destination already exists (to avoid accidental
    merges).

    Args:
        src: Source directory.
        dst: Destination directory (must not exist).

    Raises:
        FilesystemError: If source is not a directory or destination exists.
    """

    if not src.is_dir():
        raise FilesystemError(f"source is not a directory: {src}")
    if dst.exists():
        raise FilesystemError(f"destination already exists: {dst}")

    try:
        shutil.copytree(src, dst, symlinks=False)
    except OSError as exc:
        raise FilesystemError(str(exec)) from exc


def list_files(directory: Path, *, pattern: str = "*", recursive: bool = False) -> list[Path]:
    """List files in a directory matching a glob pattern.

    Args:
        directory: Directory to search.
        pattern: Glob pattern (default: "*").
        recursive: If True, search recursively (``rglob``).

    Returns:
        Sorted list of file paths (directories are excluded).
    """

    if not directory.is_dir():
        return []

    if recursive:
        matches = directory.rglob(pattern)
    else:
        matches = directory.glob(pattern)

    return sorted(p for p in matches if p.is_file())


def is_within(base: Path, target: Path) -> bool:
    """Check if ``target`` is inside ``base`` (prevents path traversal).

    Both paths are resolved to absolute paths before comparison.

    Args:
        base: Base directory.
        target: Path to test.

    Returns:
        True if ``target`` is inside ``base`` (or equal), False otherwise.
    """

    try:
        base_resolved = base.resolve()
        target_resolved = target.resolve()
        # ``relative_to`` raises ValueError if target is not under base.
        target_resolved.relative_to(base_resolved)
        return True
    except (ValueError, OSError):
        return False


def remove_file(path: Path, *, missing_ok: bool = True) -> None:
    """Remove a file safely.

    Args:
        path: File to remove.
        missing_ok: If True (default), do not raise if the file does not exist.
    """

    try:
        path.unlink()
    except FileNotFoundError:
        if not missing_ok:
            raise
    except OSError as exc:
        raise FilesystemError(str(exc)) from exc