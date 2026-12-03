# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for the debounced autosave service."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

try:
    from PySide6.QtCore import QEventLoop, QObject, QTimer
    from PySide6.QtWidgets import QApplication

    from mathix.editor.autosave import AutosaveService

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestAutosaveService(unittest.TestCase):
    def setUp(self) -> None:
        app = QApplication.instance() or QApplication(sys.argv)
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_autosave_test_"))
        self.target_file = self.tmp_dir / "note.md"
        # Short 50ms interval for fast test execution
        self.service = AutosaveService(debounce_ms=50)

    def tearDown(self) -> None:
        import shutil

        self.service.deleteLater()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_initial_state_not_dirty(self) -> None:
        """New service must start clean with no dirty flag."""
        self.assertFalse(self.service.is_dirty)
        self.assertIsNone(self.service.target_path)

    def test_set_target(self) -> None:
        """Setting target file attaches the path."""
        self.service.set_target(self.target_file)
        self.assertEqual(self.service.target_path, self.target_file)
        self.assertFalse(self.service.is_dirty)

    def test_content_change_marks_dirty_and_triggers_autosave(self) -> None:
        """Content change must mark dirty and auto-save after debounce timeout."""
        self.service.set_target(self.target_file)

        # Track signals
        saved_paths = []
        self.service.save_finished.connect(saved_paths.append)

        self.service.on_content_changed("# New Content")
        self.assertTrue(self.service.is_dirty)

        # Process Qt event loop until save completes
        loop = QEventLoop()
        self.service.save_finished.connect(lambda _: loop.quit())
        # Safety timeout so test never hangs
        QTimer.singleShot(500, loop.quit)
        loop.exec()

        self.assertFalse(self.service.is_dirty)
        self.assertEqual(len(saved_paths), 1)
        self.assertTrue(self.target_file.exists())
        self.assertEqual(self.target_file.read_text(encoding="utf-8"), "# New Content")

    def test_save_immediately(self) -> None:
        """save_immediately must write content synchronously without waiting for timer."""
        self.service.set_target(self.target_file)
        self.service.on_content_changed("# Immediate Content")

        success = self.service.save_immediately()
        self.assertTrue(success)
        self.assertFalse(self.service.is_dirty)
        self.assertEqual(self.target_file.read_text(encoding="utf-8"), "# Immediate Content")

    def test_switching_target_saves_pending_changes(self) -> None:
        """Switching target path must flush pending changes of current file first."""
        file1 = self.tmp_dir / "file1.md"
        file2 = self.tmp_dir / "file2.md"

        self.service.set_target(file1)
        self.service.on_content_changed("Content for File 1")

        # Switch to file2 before timer fires
        self.service.set_target(file2)

        # file1 should have been saved
        self.assertTrue(file1.exists())
        self.assertEqual(file1.read_text(encoding="utf-8"), "Content for File 1")
        self.assertEqual(self.service.target_path, file2)
        self.assertFalse(self.service.is_dirty)
