# SPDX-License-Identifier: GPL-3.0-only
"""A table is tidied by itself once the cursor leaves it (and never while it is being typed)."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtCore import QPoint
    from PySide6.QtWidgets import QApplication

    from mathix.editor.widgets import MarkdownEditor

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False

from mathix.i18n import tr
from mathix.platform.settings import Settings, settings_from_dict, settings_to_dict

RAW = "| a | b |\n|-|-|\n| long cell | x |"
TIDY = "| a         | b   |\n| --------- | --- |\n| long cell | x   |"


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestAutoAlign(unittest.TestCase):
    def setUp(self) -> None:
        self.app = QApplication.instance() or QApplication(sys.argv)
        self.editor = MarkdownEditor()
        self.editor.set_auto_align_tables(True)  # the user allowed it
        self.editor.resize(600, 400)
        self.editor.show()

    def tearDown(self) -> None:
        self.editor.close()
        self.editor.deleteLater()

    def _go_to_line(self, number: int, column: int = 2) -> None:
        cursor = self.editor.textCursor()
        block = self.editor.document().findBlockByNumber(number)
        cursor.setPosition(block.position() + min(column, len(block.text())))
        self.editor.setTextCursor(cursor)
        self.app.processEvents()  # the alignment is scheduled for right after the move

    def _text(self) -> str:
        return self.editor.toPlainText()

    def test_aligns_when_the_cursor_leaves_the_table(self) -> None:
        self.editor.setPlainText(f"intro\n\n{RAW}\n\nafter")
        self._go_to_line(3)  # inside the table
        self.assertEqual(self._text(), f"intro\n\n{RAW}\n\nafter")  # still being edited
        self._go_to_line(0)  # out of it
        self.assertEqual(self._text(), f"intro\n\n{TIDY}\n\nafter")

    def test_moving_between_the_rows_of_the_table_changes_nothing(self) -> None:
        self.editor.setPlainText(RAW)
        for line in (0, 1, 2, 0, 2):
            self._go_to_line(line)
        self.assertEqual(self._text(), RAW)

    def test_one_undo_gives_back_exactly_what_was_typed(self) -> None:
        self.editor.setPlainText(f"{RAW}\n\nafter")
        self.editor.document().clearUndoRedoStacks()
        self._go_to_line(1)
        self._go_to_line(4)
        self.assertEqual(self._text(), f"{TIDY}\n\nafter")
        self.editor.undo()
        self.assertEqual(self._text(), f"{RAW}\n\nafter")

    def test_the_cursor_stays_where_the_user_put_it(self) -> None:
        self.editor.setPlainText(f"{RAW}\n\nafter text")
        self._go_to_line(1)
        self._go_to_line(4, column=3)  # the line below the table, which is not edited
        cursor = self.editor.textCursor()
        self.assertEqual((cursor.blockNumber(), cursor.positionInBlock()), (4, 3))
        self.assertEqual(cursor.block().text(), "after text")

    def test_the_line_above_the_table_keeps_the_cursor_too(self) -> None:
        self.editor.setPlainText(f"title\n{RAW}")
        self._go_to_line(2)
        self._go_to_line(0, column=3)
        self.assertEqual(self.editor.textCursor().block().text(), "title")
        self.assertEqual(self.editor.textCursor().positionInBlock(), 3)

    def test_going_from_one_table_straight_into_another_aligns_the_first(self) -> None:
        self.editor.setPlainText(f"{RAW}\n\n| p | q |\n|-|-|\n| 1 | 2 |")
        self._go_to_line(1)
        self._go_to_line(4)  # a click that lands in the second table
        self.assertTrue(self._text().startswith(TIDY))

    def test_can_be_turned_off(self) -> None:
        self.editor.set_auto_align_tables(False)
        self.editor.setPlainText(f"{RAW}\n\nafter")
        self._go_to_line(1)
        self._go_to_line(4)
        self.assertEqual(self._text(), f"{RAW}\n\nafter")

    def test_a_read_only_note_is_never_touched(self) -> None:
        self.editor.setPlainText(f"{RAW}\n\nafter")
        self._go_to_line(1)
        self.editor.setReadOnly(True)
        self._go_to_line(4)
        self.assertEqual(self._text(), f"{RAW}\n\nafter")

    def test_a_table_inside_a_code_block_is_never_touched(self) -> None:
        text = f"```\n{RAW}\n```\n\nafter"
        self.editor.setPlainText(text)
        self._go_to_line(2)
        self._go_to_line(4)
        self.assertEqual(self._text(), text)

    def test_opening_a_note_does_not_rewrite_its_tables(self) -> None:
        self.editor.setPlainText(f"{RAW}\n\nafter")
        self.app.processEvents()
        self.assertEqual(self._text(), f"{RAW}\n\nafter")

    def test_text_without_bars_is_never_touched(self) -> None:
        text = "just a line\nand another one\n\nA | B in prose, no delimiter row"
        self.editor.setPlainText(text)
        for line in (0, 3, 1):
            self._go_to_line(line)
        self.assertEqual(self._text(), text)

    def test_typing_a_new_row_is_not_disturbed(self) -> None:
        self.editor.setPlainText(TIDY)
        self._go_to_line(2, column=100)
        self.editor.insertPlainText("\n| new row | 1 |")  # the cursor stays in the table
        self.assertTrue(self._text().endswith("| new row | 1 |"))
        self.assertIn("|-|-|", RAW)  # (sanity: the helper strings are what the tests expect)


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestTableMenu(unittest.TestCase):
    def setUp(self) -> None:
        self.app = QApplication.instance() or QApplication(sys.argv)
        self.editor = MarkdownEditor()
        self.editor.set_auto_align_tables(False)  # so only the menu can change the text
        self.editor.resize(600, 400)
        self.editor.show()

    def tearDown(self) -> None:
        self.editor.close()
        self.editor.deleteLater()

    def _point_on_line(self, number: int) -> QPoint:
        block = self.editor.document().findBlockByNumber(number)
        cursor = self.editor.textCursor()
        cursor.setPosition(block.position() + 1)
        return self.editor.cursorRect(cursor).center()

    def _format_action(self, menu):  # type: ignore[no-untyped-def]
        label = tr("editor.menu_format_table")
        return next((a for a in menu.actions() if a.text() == label), None)

    def test_the_menu_offers_it_on_a_table_and_it_works(self) -> None:
        self.editor.setPlainText(f"intro\n\n{RAW}")
        menu = self.editor._context_menu(self._point_on_line(3))
        action = self._format_action(menu)
        self.assertIsNotNone(action)
        action.trigger()
        self.assertEqual(self._text_after(), f"intro\n\n{TIDY}")

    def _text_after(self) -> str:
        return self.editor.toPlainText()

    def test_the_menu_does_not_offer_it_elsewhere_or_when_read_only(self) -> None:
        self.editor.setPlainText(f"intro\n\n{RAW}")
        self.assertIsNone(self._format_action(self.editor._context_menu(self._point_on_line(0))))
        self.editor.setReadOnly(True)
        self.assertIsNone(self._format_action(self.editor._context_menu(self._point_on_line(3))))


class TestAutoAlignSetting(unittest.TestCase):
    def test_off_until_the_user_allows_it_and_round_trips(self) -> None:
        self.assertFalse(Settings().auto_align_tables)
        saved = settings_to_dict(Settings(auto_align_tables=True))
        self.assertTrue(settings_from_dict(saved).auto_align_tables)

    def test_a_wrong_type_falls_back_to_the_default(self) -> None:
        self.assertFalse(settings_from_dict({"auto_align_tables": "yes"}).auto_align_tables)

    def test_a_new_editor_never_edits_by_itself(self) -> None:
        if not PYSIDE_AVAILABLE:
            self.skipTest("PySide6 is not installed")
        QApplication.instance() or QApplication(sys.argv)
        editor = MarkdownEditor()
        editor.setPlainText(f"{RAW}\n\nafter")
        for number in (1, 4):
            cursor = editor.textCursor()
            cursor.setPosition(editor.document().findBlockByNumber(number).position())
            editor.setTextCursor(cursor)
            QApplication.processEvents()
        self.assertEqual(editor.toPlainText(), f"{RAW}\n\nafter")
        editor.deleteLater()


if __name__ == "__main__":
    unittest.main()
