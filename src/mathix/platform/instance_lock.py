# SPDX-License-Identifier: GPL-3.0-only
"""One running Mathix per user: a lock file held while the app is open.

Two copies would share the same config, library list and notes, and could overwrite each
other. The lock uses ``flock``: the system releases it by itself when the process ends
(even by a crash), so a leftover file never blocks the next start. On Windows the same
idea uses ``msvcrt.locking`` on the first byte of the file. Where neither exists the lock
does nothing and always succeeds.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import IO

try:
    import fcntl
except ImportError:  # pragma: no cover - not available on Windows
    fcntl = None  # type: ignore[assignment]

try:
    import msvcrt
except ImportError:  # pragma: no cover - only exists on Windows
    msvcrt = None  # type: ignore[assignment]


class InstanceLock:
    """Holds an exclusive lock on ``path`` from ``acquire`` until ``release`` or exit."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._handle: IO[str] | None = None

    def acquire(self) -> bool:
        """Try to take the lock. False means another Mathix already holds it."""
        if fcntl is None and msvcrt is None:
            return True
        self._path.parent.mkdir(parents=True, exist_ok=True)
        handle = self._path.open("a+", encoding="utf-8")
        try:
            self._lock(handle)
        except OSError:
            handle.close()
            return False
        handle.seek(0)
        handle.truncate()
        handle.write(str(os.getpid()))
        handle.flush()
        self._handle = handle
        return True

    @staticmethod
    def _lock(handle: IO[str]) -> None:
        """Take the system lock on ``handle``; raises ``OSError`` if someone else has it."""
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        else:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)

    def release(self) -> None:
        """Give the lock back (safe to call when not held)."""
        if self._handle is None:
            return
        self._handle.close()  # closing the file releases the lock
        self._handle = None
