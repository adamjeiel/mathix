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

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal, Slot

from mathix.platform.atomic_write import AtomicWriteError
from mathix.platform.config import load_settings
from mathix.platform.file_stamp import FileStamp, changed_since, take_stamp
from mathix.platform.text_file import TextFormat, write_text_file


class AutosaveService(QObject):
    """Manages automatic debounced saving for the active note file.

    Signals:
        save_started: Emitted when a background write operation begins.
        save_finished: Emitted when a note has been successfully written to disk.
        save_failed: Emitted when the atomic write fails (passes error message).
        dirty_changed: Emitted when the modified (dirty) status changes.
        external_change_detected: Emitted instead of writing when the file was
            changed on disk by someone else since it was loaded or last saved.
            Saving stays blocked until ``keep_my_version`` or
            ``discard_pending`` is called.
    """

    save_started = Signal()
    save_finished = Signal(Path)
    save_failed = Signal(Path, str)
    dirty_changed = Signal(bool)
    external_change_detected = Signal(Path)

    def __init__(
        self,
        parent: QObject | None = None,
        *,
        debounce_ms: int | None = None,
    ) -> None:
        """Start with no file attached; ``debounce_ms`` defaults to the saved setting."""
        super().__init__(parent)

        # Active file state
        self._target_path: Path | None = None
        self._pending_content: str | None = None
        self._is_dirty: bool = False
        self._stamp: FileStamp | None = None  # fingerprint of the file as we last saw it
        self._conflict: bool = False  # disk changed under us; writing is blocked
        self._text_format = TextFormat()  # line ending and BOM of the open note
        # Where to read the text when it is time to save (the editor), so typing does not
        # have to copy the whole document on every keystroke.
        self._text_provider: Callable[[], str] | None = None

        # Debounce timer
        interval = (
            debounce_ms
            if debounce_ms is not None
            else load_settings().autosave_interval_ms  # clamped to the allowed range
        )
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(interval)
        self._timer.timeout.connect(self._perform_save)

    # -----------------------------------------------------------------------
    # Properties
    # -----------------------------------------------------------------------

    @property
    def target_path(self) -> Path | None:
        """Return the target file path currently being tracked."""
        return self._target_path

    @property
    def text_format(self) -> TextFormat:
        """Line ending and BOM the open note had on disk (kept when saving)."""
        return self._text_format

    @property
    def is_dirty(self) -> bool:
        """True if there are unsaved pending changes."""
        return self._is_dirty

    @property
    def pending_content(self) -> str | None:
        """Text typed but not yet written to disk, if any."""
        if self._pending_content is None and self._is_dirty and self._text_provider is not None:
            return self._text_provider()
        return self._pending_content

    @property
    def has_conflict(self) -> bool:
        """True while the file changed on disk and the user has not decided yet."""
        return self._conflict

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    def set_text_provider(self, provider: Callable[[], str] | None) -> None:
        """Say where the current text can be read when saving (see ``on_edited``)."""
        self._text_provider = provider

    def set_debounce_ms(self, milliseconds: int) -> None:
        """Change how long to wait after the last keystroke before saving."""
        self._timer.setInterval(milliseconds)

    def set_target(self, target_path: Path | None, text_format: TextFormat | None = None) -> bool:
        """Set or change the file path to be saved.

        If the current file has pending changes, they are written first. When that
        write fails (disk full, permission, or the file changed on disk), the target
        is **not** changed and the typed text stays pending, so nothing is lost.

        Args:
            target_path: Absolute path to the destination note file, or None
                to detach the autosave service.
            text_format: Line ending and BOM to use when saving the new target.

        Returns:
            True if the target was changed, False if the old one was kept.
        """
        if self._is_dirty and self._target_path is not None and not self.save_immediately():
            return False

        self._timer.stop()
        self._target_path = target_path
        self._text_format = text_format or TextFormat()
        self._pending_content = None
        self._stamp = take_stamp(target_path) if target_path is not None else None
        self._conflict = False
        self._set_dirty(False)
        return True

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

    def on_edited(self) -> None:
        """The text changed. Only marks it unsaved and restarts the timer.

        Unlike ``on_content_changed`` it does not receive the text: it is read from the
        provider (see ``set_text_provider``) when the save happens.
        """
        if self._target_path is None or self._text_provider is None:
            return
        self._pending_content = None
        self._set_dirty(True)
        self._timer.start()

    def keep_my_version(self) -> bool:
        """Resolve an external-change conflict by overwriting the disk with our text.

        Returns:
            True if the text was written.
        """
        self._conflict = False
        if self._target_path is not None:
            self._stamp = take_stamp(self._target_path)  # accept the disk as it is now
        return self.save_immediately()

    def discard_pending(self) -> None:
        """Drop unsaved text (the caller already preserved it) and clear any conflict."""
        self._timer.stop()
        self._pending_content = None
        self._conflict = False
        self._set_dirty(False)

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
        content = self.pending_content
        if not self._is_dirty or self._target_path is None or content is None:
            return True

        if self._conflict:
            return False  # waiting for the user's decision; never overwrite meanwhile
        if changed_since(self._target_path, self._stamp):
            self._conflict = True
            self._timer.stop()
            self.external_change_detected.emit(self._target_path)
            return not self._is_dirty  # True if the handler resolved it on the spot

        self.save_started.emit()

        try:
            # Execute atomic write using the platform layer
            write_text_file(self._target_path, content, self._text_format)
            self._stamp = take_stamp(self._target_path)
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
