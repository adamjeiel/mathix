# SPDX-License-Identifier: GPL-3.0-only
"""Cheap fingerprint of a file, used to notice edits made outside Mathix.

The disk is the source of truth: another program (a file manager, a sync tool,
another editor) may change a note while it is open here. A stamp taken when the
note is loaded or saved can be compared later, right before writing, so Mathix
never silently overwrites someone else's change.
"""

from __future__ import annotations

from pathlib import Path

# (modification time in nanoseconds, size in bytes)
FileStamp = tuple[int, int]


def take_stamp(path: Path) -> FileStamp | None:
    """Return the stamp of ``path``, or ``None`` if it does not exist or is unreadable."""
    try:
        info = path.stat()
    except OSError:
        return None
    return (info.st_mtime_ns, info.st_size)


def changed_since(path: Path, stamp: FileStamp | None) -> bool:
    """Tell whether ``path`` differs from the state recorded in ``stamp``.

    A missing file counts as a change when a stamp had been recorded (the file
    was deleted or moved), and a file that appeared where none existed also
    counts. ``None`` against ``None`` means "still not there": no change.
    """
    return take_stamp(path) != stamp
