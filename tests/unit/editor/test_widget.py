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

    def test_text_insertion_emits_text_changed(self) -> None:
        """Editing text must trigger Qt's textChanged signal."""
        received = []
        self.editor.textChanged.connect(lambda: received.append(True))

        self.editor.setPlainText("# Header\nSome text")
        self.assertTrue(received)

    def test_insert_math_symbol_at_cursor(self) -> None:
        """insert_math_symbol must place text precisely at the cursor location."""
        self.editor.setPlainText("Formula: ")
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.editor.setTextCursor(cursor)

        self.editor.insert_math_symbol("\\alpha + \\beta")
        self.assertEqual(self.editor.toPlainText(), "Formula: \\alpha + \\beta")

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


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestEditorAudit(unittest.TestCase):
    def setUp(self) -> None:
        QApplication.instance() or QApplication(sys.argv)
        self.editor = MarkdownEditor()

    def tearDown(self) -> None:
        self.editor.deleteLater()

    def test_insert_snippet_places_the_cursor_inside_the_template(self) -> None:
        self.editor.setPlainText("a ")
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.editor.setTextCursor(cursor)
        self.editor.insert_snippet("\\frac{}{}", cursor_back=3)
        self.assertEqual(self.editor.toPlainText(), "a \\frac{}{}")
        self.assertEqual(self.editor.textCursor().position(), len("a \\frac{"))

    def test_insert_snippet_replaces_the_selection_only_when_asked(self) -> None:
        self.editor.setPlainText("word")
        cursor = self.editor.textCursor()
        cursor.select(cursor.SelectionType.Document)
        self.editor.setTextCursor(cursor)
        self.editor.insert_snippet("\\alpha")
        self.assertEqual(self.editor.toPlainText(), "word\\alpha")

        cursor = self.editor.textCursor()
        cursor.select(cursor.SelectionType.Document)
        self.editor.setTextCursor(cursor)
        self.editor.insert_snippet("\\sqrt{x}", replace_selection=True)
        self.assertEqual(self.editor.toPlainText(), "\\sqrt{x}")

    def test_selected_text_uses_real_line_breaks(self) -> None:
        self.editor.setPlainText("a\nb")
        cursor = self.editor.textCursor()
        cursor.select(cursor.SelectionType.Document)
        self.editor.setTextCursor(cursor)
        self.assertEqual(self.editor.selected_text(), "a\nb")

    def test_painting_the_grid_does_not_leave_the_viewport_double_painted(self) -> None:
        from PySide6.QtCore import QtMsgType, qInstallMessageHandler

        messages: list[str] = []

        def handler(kind: QtMsgType, context: object, message: str) -> None:
            messages.append(message)

        previous = qInstallMessageHandler(handler)
        try:
            self.editor.resize(300, 200)
            self.editor.setPlainText("x\n" * 20)
            self.editor.grab()  # forces a paint with the grid on
        finally:
            qInstallMessageHandler(previous)
        self.assertEqual([m for m in messages if "QPainter" in m], [])
