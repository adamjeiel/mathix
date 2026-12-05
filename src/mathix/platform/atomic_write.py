# SPDX-License-Identifier: GPL-3.0-only
"""Atomic file writing utilities for Mathix.

Writing a file in place risks leaving a truncated or corrupted file if the
process crashes or the machine loses power mid-write. This module writes the
new content to a temporary file in the same directory, flushes it to disk, and
then atomically replaces the target. Because the temporary file lives on the
same filesystem as the target, the final ``os.replace`` is atomic.

The module belongs to the platform layer and therefore raises its own
``AtomicWriteError`` instead of importing core exceptions. Higher layers (for
example note repositories) translate this error into their own domain errors.
"""

from __future__ import annotations

import contextlib
import os
import tempfile
from pathlib import Path


class AtomicWriteError(OSError):
    """Raised when an atomic write cannot be completed safely.

    Subclassing ``OSError`` keeps the exception compatible with code that
    already handles filesystem errors, while giving callers a specific type to
    catch when they need to react to a failed atomic write.
    """


def _fsync_directory(directory: Path) -> None:
    """Flush a directory entry to disk so a rename survives a crash.

    Args:
        directory: Directory whose metadata should be synchronized.
    """

    # Opening a directory as a file descriptor is supported on Linux and lets
    # us fsync the directory itself, ensuring the rename is durable. Some
    # filesystems do not support this, so failures are ignored on purpose.
    try:
        fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        # Directory fsync is a durability best-effort; not all filesystems
        # support it, and failing here must not discard a successful write.
        pass
    finally:
        os.close(fd)


def _atomic_write(path: Path, data: bytes) -> None:
    """Write ``data`` to ``path`` atomically.

    Args:
        path: Destination file path.
        data: Raw bytes to write.

    Raises:
        AtomicWriteError: If the destination is a symlink or the write fails.
    """

    # Refuse to write through a symlink. Replacing the link target could modify
    # an unexpected file, so we fail loudly instead of following the link.
    if path.is_symlink():
        raise AtomicWriteError(f"refusing to write through symlink: {path}")

    # Resolve the parent directory so the temporary file is created next to the
    # destination, guaranteeing it lives on the same filesystem.
    directory = path.parent

    # Capture the existing file mode (if any) so an overwrite preserves the
    # permissions the user already had instead of resetting them.
    try:
        existing_mode = path.stat().st_mode
    except FileNotFoundError:
        existing_mode = None

    tmp_name: str | None = None
    try:
        # Create a temporary file in the destination directory. ``delete=False``
        # keeps it on disk so we can rename it after flushing.
        fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=directory)

        # Write all bytes and flush the Python buffer to the operating system.
        # The context manager closes the descriptor even if the write fails.
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            # Force the data to physical storage before the rename so a crash
            # cannot leave an empty or partial target file.
            os.fsync(handle.fileno())

        # Restore the original permissions when overwriting an existing file.
        # New files keep the private mode created by ``mkstemp`` (0600).
        if existing_mode is not None:
            Path(tmp_name).chmod(existing_mode)

        # Atomically replace the destination with the fully written temp file.
        Path(tmp_name).replace(path)
        # Clear the name so the cleanup block below does not delete the target.
        tmp_name = None

        # Persist the directory entry so the rename itself is durable.
        _fsync_directory(directory)
    except OSError as exc:
        # Normalize any low-level filesystem failure into our specific error so
        # callers can handle atomic-write problems uniformly.
        raise AtomicWriteError(str(exc)) from exc
    finally:
        # Clean up the temporary file if it still exists (failure path only).
        if tmp_name is not None:
            with contextlib.suppress(FileNotFoundError):
                Path(tmp_name).unlink()


def atomic_write_bytes(path: Path, data: bytes) -> None:
    """Atomically write raw bytes to ``path``."""

    # Delegate to the shared implementation so byte writes follow the exact
    # same safety guarantees as text writes.
    _atomic_write(path, data)


def atomic_write_text(
    path: Path,
    content: str,
    *,
    encoding: str = "utf-8",
    newline: str = "",
) -> None:
    """Atomically write text to ``path`` using UTF-8 by default.

    Args:
        path: Destination file path.
        content: Text to write.
        encoding: Text encoding; UTF-8 by default to match Markdown notes.
        newline: Newline translation mode. The default ``""`` writes the text
            verbatim; any other value replaces ``"\\n"`` with that sequence
            before encoding.
    """

    # Encode explicitly (rather than using text mode) so the byte-level write
    # path is identical to ``atomic_write_bytes``. The default empty newline
    # keeps the exact characters in ``content`` without platform translation.
    if newline == "":
        data = content.encode(encoding)
    else:
        data = content.replace("\n", newline).encode(encoding)

    # Hand the encoded bytes to the shared atomic writer.
    _atomic_write(path, data)
