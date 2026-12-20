# SPDX-License-Identifier: GPL-3.0-only
"""Tidying Markdown tables: equal column widths, and never losing or rewording the text."""

from __future__ import annotations

import sys
import unittest
from typing import ClassVar

from mathix.editor.markdown.tables import (
    display_width,
    find_table,
    format_table,
    is_delimiter_row,
    split_row,
)

try:
    from PySide6.QtWidgets import QApplication

    from mathix.editor.widgets import MarkdownEditor

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


class TestSplitRow(unittest.TestCase):
    def test_plain_row(self) -> None:
        self.assertEqual(split_row("| a | b |"), ["a", "b"])

    def test_row_without_outer_bars(self) -> None:
        self.assertEqual(split_row("a | b"), ["a", "b"])

    def test_empty_cells_are_kept(self) -> None:
        self.assertEqual(split_row("| a |  | c |"), ["a", "", "c"])
        self.assertEqual(split_row("| a | |"), ["a", ""])

    def test_bars_in_code_and_formulas_are_not_borders(self) -> None:
        self.assertEqual(split_row("| `a|b` | $|x|$ |"), ["`a|b`", "$|x|$"])

    def test_escaped_bar_is_not_a_border(self) -> None:
        self.assertEqual(split_row(r"| a \| b | c |"), [r"a \| b", "c"])
        # Two backslashes escape themselves, so the bar after them IS a border.
        self.assertEqual(split_row("| a \\\\| c |"), ["a \\\\", "c"])

    def test_delimiter_row_detection(self) -> None:
        for text in ("|---|---|", "| :--- | :-: | ---: |", "--|--"):
            self.assertTrue(is_delimiter_row(text), text)
        for text in ("| a | b |", "| --- | x |", "| - - |"):
            self.assertFalse(is_delimiter_row(text), text)


class TestFormatTable(unittest.TestCase):
    def test_the_table_from_issue_16(self) -> None:
        raw = [
            "| Característica | PySide6 | PyQt6 |",
            "|---|---|---|",
            "| Licença | LGPL | GPL |",
        ]
        self.assertEqual(
            format_table(raw),
            [
                "| Característica | PySide6 | PyQt6 |",
                "| -------------- | ------- | ----- |",
                "| Licença        | LGPL    | GPL   |",
            ],
        )

    def test_every_line_has_the_same_display_width(self) -> None:
        out = format_table(["| a | bbbbbb |", "|-|-|", "| cccc | d |", "| 日本語 | e |"])
        self.assertEqual(len({display_width(line) for line in out}), 1)

    def test_alignment_marks_are_kept_and_used(self) -> None:
        out = format_table(
            ["| a | b | c |", "|:--|:-:|--:|", "| 1 | 2 | 3 |", "| long | long | long |"]
        )
        self.assertEqual(out[1], "| :--- | :--: | ---: |")
        self.assertEqual(out[2], "| 1    |  2   |    3 |")

    def test_short_rows_are_filled_and_long_rows_lose_nothing(self) -> None:
        out = format_table(["| a | b |", "|---|---|", "| 1 |", "| 1 | 2 | 3 |"])
        self.assertEqual(len(split_row(out[2])), 3)
        self.assertEqual(split_row(out[3]), ["1", "2", "3"])

    def test_text_inside_cells_is_never_changed(self) -> None:
        raw = ["| f | note |", "|-|-|", r"| $x^2$ | `a\|b` and \| |"]
        out = format_table(raw)
        self.assertEqual(split_row(out[2]), ["$x^2$", r"`a\|b` and \|"])

    def test_indentation_is_kept_for_a_table_in_a_list(self) -> None:
        out = format_table(["  | a | b |", "  |-|-|", "  | 1 | 2 |"])
        self.assertTrue(all(line.startswith("  | ") for line in out))

    def test_formatting_twice_changes_nothing(self) -> None:
        once = format_table(["| a |b|", "|:-|-:|", "|longer cell|x|"])
        self.assertEqual(format_table(once), once)


class TestFindTable(unittest.TestCase):
    LINES: ClassVar[list[str]] = ["text", "| a | b |", "|---|---|", "| 1 | 2 |", "", "| x | y |"]

    def test_finds_the_table_from_any_of_its_lines(self) -> None:
        for index in (1, 2, 3):
            self.assertEqual(find_table(self.LINES[:4], index), (1, 3), index)

    def test_a_line_outside_or_a_row_without_a_delimiter_is_not_a_table(self) -> None:
        self.assertIsNone(find_table(self.LINES[:4], 0))
        self.assertIsNone(find_table(["| x | y |", "| 1 | 2 |"], 0))

    def test_header_and_delimiter_must_have_the_same_number_of_cells(self) -> None:
        self.assertIsNone(find_table(["| a | b | c |", "|---|---|", "| 1 | 2 |"], 0))

    def test_blocked_lines_are_never_a_table(self) -> None:
        self.assertIsNone(find_table(self.LINES[1:4], 1, blocked=[True, True, True]))


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestEditorFormatsTables(unittest.TestCase):
    def setUp(self) -> None:
        QApplication.instance() or QApplication(sys.argv)
        self.editor = MarkdownEditor()

    def tearDown(self) -> None:
        self.editor.deleteLater()

    def _put_cursor_on_line(self, number: int) -> None:
        cursor = self.editor.textCursor()
        cursor.setPosition(self.editor.document().findBlockByNumber(number).position() + 2)
        self.editor.setTextCursor(cursor)

    def test_formats_the_table_under_the_cursor_and_nothing_else(self) -> None:
        self.editor.setPlainText("# T\n\n| a | b |\n|-|-|\n| long cell | x |\n\nafter  text")
        self._put_cursor_on_line(3)
        self.assertTrue(self.editor.format_table_at_cursor())
        self.assertEqual(
            self.editor.toPlainText(),
            "# T\n\n| a         | b   |\n| --------- | --- |\n| long cell | x   |\n\nafter  text",
        )
        # The cursor stays on the same row.
        self.assertEqual(self.editor.textCursor().blockNumber(), 3)

    def test_is_one_undo_step(self) -> None:
        original = "| a | b |\n|-|-|\n| long cell | x |"
        self.editor.setPlainText(original)
        self.editor.document().clearUndoRedoStacks()
        self._put_cursor_on_line(0)
        self.editor.format_table_at_cursor()
        self.editor.undo()
        self.assertEqual(self.editor.toPlainText(), original)

    def test_a_table_inside_a_code_block_is_left_alone(self) -> None:
        text = "```\n| a | b |\n|-|-|\n| long cell | x |\n```"
        self.editor.setPlainText(text)
        self._put_cursor_on_line(2)
        self.assertFalse(self.editor.format_table_at_cursor())
        self.assertEqual(self.editor.toPlainText(), text)

    def test_outside_a_table_or_already_tidy_it_does_nothing(self) -> None:
        self.editor.setPlainText("just text\n\n| a   | b   |\n| --- | --- |\n| 1   | 2   |")
        self._put_cursor_on_line(0)
        self.assertFalse(self.editor.format_table_at_cursor())
        self._put_cursor_on_line(3)
        self.assertFalse(self.editor.format_table_at_cursor())


if __name__ == "__main__":
    unittest.main()
