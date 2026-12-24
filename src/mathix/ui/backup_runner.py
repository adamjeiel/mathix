# SPDX-License-Identifier: GPL-3.0-only
"""Runs the automatic backup in a worker thread so the window never freezes.

Zipping a big library can take seconds. The periodic backup therefore runs in Qt's
thread pool; only one runs at a time (a request while one is running is skipped, the
next timer tick will try again). The result comes back to the window as a signal.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

from mathix.platform.backup import BackupOutcome, run_backup_safely


class _Done(QObject):
    """Carrier of the signal: a QRunnable is not a QObject and cannot emit by itself."""

    finished = Signal(object)


class _Job(QRunnable):
    """One backup run, executed on a worker thread."""

    def __init__(self, library_root: Path, backup_root: Path, keep: int, done: _Done) -> None:
        super().__init__()
        self._args = (library_root, backup_root, keep)
        self._done = done
        self.setAutoDelete(True)

    def run(self) -> None:
        library_root, backup_root, keep = self._args
        outcome = run_backup_safely(library_root, backup_root, keep=keep)
        self._done.finished.emit(outcome)


class BackupRunner(QObject):
    """Starts backups in the background; emits ``finished(BackupOutcome)`` in the GUI thread."""

    finished = Signal(object)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)
        self._running = False
        self._done = _Done(self)
        self._done.finished.connect(self._on_done)

    @property
    def running(self) -> bool:
        return self._running

    def start(self, library_root: Path, backup_root: Path, keep: int) -> bool:
        """Begin a backup unless one is already running. Returns True if it started."""
        if self._running:
            return False
        self._running = True
        self._pool.start(_Job(library_root, backup_root, keep, self._done))
        return True

    def wait(self, timeout_ms: int = 60_000) -> bool:
        """Block until the running backup ends (used when closing). False on timeout."""
        return self._pool.waitForDone(timeout_ms)

    @Slot(object)
    def _on_done(self, outcome: BackupOutcome) -> None:
        self._running = False
        self.finished.emit(outcome)
