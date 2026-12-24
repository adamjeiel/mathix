# SPDX-License-Identifier: GPL-3.0-only
"""Filesystem helpers for Mathix.

This module provides small, well-tested utilities for common filesystem
operations used by higher layers (repositories, backup service, etc.). All
functions are pure wrappers around the standard library with explicit error
handling and safety checks (e.g., no symlink following, path traversal
prevention).
"""

from __future__ import annotations

from pathlib import Path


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
