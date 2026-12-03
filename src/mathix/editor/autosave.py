# SPDX-License-Identifier: GPL-3.0-only
"""Autosave management for the Mathix editor.

This module coordinates automatic background saving of modified note files.
When the user edits text in the editor widget, a debounced timer is triggered.
When the user pauses typing (default: 1000ms, configurable via ``config.py``),
the content is written to disk atomically using ``platform.atomic_write``.

The service emits Qt signals to report save progress and errors to the UI
without blocking the writing surface.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

try:
    from PySide6.QtCore import QObject, QTimer, Signal, Slot

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False
    QObject = object  # type: ignore

from mathix.platform.atomic_write import AtomicWriteError, atomic_write_text
from mathix.platform.config import get_config_value


class AutosaveService(QObject):
    """Manages automatic debounced saving for the active note file.

    Signals:
        save_started: Emitted when a background write operation begins.
        save_finished: Emitted when a note has been successfully written to disk.
        save_failed: Emitted when the atomic write fails (passes error message).
        dirty_changed: Emitted when the modified (dirty) status changes.
    """

    save_started = Signal()
    save_finished = Signal(Path)
    save_failed = Signal(Path, str)
    dirty_changed = Signal(bool)

    def __init__(
        self,
        parent: Optional[QObject] = None,
        *,
        debounce_ms: Optional[int] = None,
    ) -> None:
        super().__init__(parent)

        # Active file state
        self._target_path: Optional[Path] = None
        self._pending_content: Optional[str] = None
        self._is_dirty: bool = False

        # Debounce timer
        interval = (
            debounce_ms
            if debounce_ms is not None
            else get_config_value("autosave_interval_ms", 1000)
        )
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(interval)
        self._timer.timeout.connect(self._perform_save)

    # -----------------------------------------------------------------------
    # Properties
    # -----------------------------------------------------------------------

    @property
    def target_path(self) -> Optional[Path]:
        """Return the target file path currently being tracked."""
        return self._target_path

    @property
    def is_dirty(self) -> bool:
        """True if there are unsaved pending changes."""
        return self._is_dirty

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    def set_target(self, target_path: Optional[Path]) -> None:
        """Set or change the file path to be saved.

        If a previous file has pending changes, it is saved immediately before
        switching targets.

        Args:
            target_path: Absolute path to the destination note file, or None
                to detach the autosave service.
        """
        # Save any unsaved changes for the old target before switching
        if self._is_dirty and self._target_path is not None:
            self.save_immediately()

        self._timer.stop()
        self._target_path = target_path
        self._pending_content = None
        self._set_dirty(False)

    @Slot(str)
    def on_content_changed(self, new_content: str) -> None:
        """Receive updated content from the editor widget.

        Resets the debounced timer. Saving will occur after the user pauses
        typing for the configured interval.

        Args:
            new_content: Full updated document text from the editor.
        """
        if self._target_path is None:
            return

        self._pending_content = new_content
        self._set_dirty(True)

        # Restart debounced timer
        self._timer.start()

    def save_immediately(self) -> bool:
        """Force an immediate save of any pending changes, bypassing the timer.

        Returns:
            True if the save succeeded (or if there was nothing to save),
            False if the save failed.
        """
        self._timer.stop()
        return self._perform_save()

    # -----------------------------------------------------------------------
    # Internal save logic
    # -----------------------------------------------------------------------

    def _set_dirty(self, value: bool) -> None:
        if self._is_dirty != value:
            self._is_dirty = value
            self.dirty_changed.emit(self._is_dirty)

    def _perform_save(self) -> bool:
        """Execute the atomic write operation."""
        if not self._is_dirty or self._target_path is None or self._pending_content is None:
            return True

        self.save_started.emit()

        try:
            # Execute atomic write using the platform layer
            atomic_write_text(self._target_path, self._pending_content)
            self._set_dirty(False)
            self.save_finished.emit(self._target_path)
            return True
        except AtomicWriteError as exc:
            error_msg = str(exc)
            self.save_failed.emit(self._target_path, error_msg)
            return False
        except Exception as exc:
            error_msg = f"Unexpected error: {exc}"
            self.save_failed.emit(self._target_path, error_msg)
            return False
