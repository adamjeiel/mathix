# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for the native Qt Markdown editor widget and syntax highlighter."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QFont
    from mathix.editor.widgets import EditorState, MarkdownEditor
    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestMarkdownEditorWidget(unittest.TestCase):
    def setUp(self) -> None:
        app = QApplication.instance() or QApplication(sys.argv)
        self.editor = MarkdownEditor()

    def tearDown(self) -> None:
        self.editor.deleteLater()

    def test_editor_initialization(self) -> None:
        """Editor must initialize with empty text and valid default font."""
        self.assertEqual(self.editor.toPlainText(), "")
        # Correct way to check for monospace style hint in QFont
        self.assertEqual(self.editor.font().styleHint(), QFont.StyleHint.Monospace)

    def test_text_insertion_emits_content_changed(self) -> None:
        """Editing text must trigger the content_changed signal."""
        received = []
        self.editor.content_changed.connect(received.append)

        self.editor.setPlainText("# Header\nSome text")
        self.assertIn("# Header\nSome text", received)

    def test_insert_math_symbol_at_cursor(self) -> None:
        """insert_math_symbol must place text precisely at the cursor location."""
        self.editor.setPlainText("Formula: ")
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.editor.setTextCursor(cursor)

        self.editor.insert_math_symbol("\\alpha + \\beta")
        self.assertEqual(self.editor.toPlainText(), "Formula: \\alpha + \\beta")

    def test_editor_state_save_and_restore(self) -> None:
        """get_state and restore_state must preserve content and cursor position."""
        self.editor.setPlainText("First line\nSecond line")
        cursor = self.editor.textCursor()
        cursor.setPosition(5)
        self.editor.setTextCursor(cursor)

        state = self.editor.get_state()
        self.assertEqual(state.content, "First line\nSecond line")
        self.assertEqual(state.cursor_position, 5)

        # Clear and restore
        self.editor.setPlainText("")
        self.editor.restore_state(state)

        self.assertEqual(self.editor.toPlainText(), "First line\nSecond line")
        self.assertEqual(self.editor.textCursor().position(), 5)

    def test_line_number_area_width_calculation(self) -> None:
        """Line number margin width must expand appropriately for digit counts."""
        self.editor.setPlainText("Line\n" * 5)
        w1 = self.editor.line_number_area_width()

        self.editor.setPlainText("Line\n" * 150)
        w2 = self.editor.line_number_area_width()

        self.assertGreater(w2, w1)
