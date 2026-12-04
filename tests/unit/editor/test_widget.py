# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for the native Qt Markdown editor widget and syntax highlighter."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtGui import QTextCursor
    from PySide6.QtWidgets import QApplication

    from mathix.editor.widgets import MarkdownEditor

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestMarkdownEditorWidget(unittest.TestCase):
    def setUp(self) -> None:
        QApplication.instance() or QApplication(sys.argv)
        self.editor = MarkdownEditor()

    def tearDown(self) -> None:
        self.editor.deleteLater()

    def test_editor_initialization(self) -> None:
        """Editor must initialize with empty text and Helvetica font."""
        self.assertEqual(self.editor.toPlainText(), "")
        self.assertEqual(self.editor.font().family(), "Helvetica")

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

    def _select(self, start: int, end: int) -> None:
        cursor = self.editor.textCursor()
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        self.editor.setTextCursor(cursor)

    def test_toggle_bold_wraps_and_unwraps_selection(self) -> None:
        self.editor.setPlainText("hello world")
        self._select(0, 5)
        self.editor.toggle_bold()
        self.assertEqual(self.editor.toPlainText(), "**hello** world")
        self.assertEqual(self.editor.textCursor().selectedText(), "hello")
        self.editor.toggle_bold()
        self.assertEqual(self.editor.toPlainText(), "hello world")

    def test_toggle_italic_with_no_selection_puts_cursor_between(self) -> None:
        self.editor.setPlainText("ab")
        self._select(1, 1)
        self.editor.toggle_italic()
        self.assertEqual(self.editor.toPlainText(), "a**b")
        self.assertEqual(self.editor.textCursor().position(), 2)

    def test_italic_over_bold_makes_bold_italic(self) -> None:
        self.editor.setPlainText("**hi**")
        self._select(2, 4)
        self.editor.toggle_italic()
        self.assertEqual(self.editor.toPlainText(), "***hi***")
