# SPDX-License-Identifier: GPL-3.0-only
"""The formula card under the cursor and the rules for showing it (needs Qt and matplotlib)."""

from __future__ import annotations

import sys
import unittest

try:
    import matplotlib  # noqa: F401
    from PySide6.QtCore import QPoint, QRect
    from PySide6.QtGui import QTextCursor
    from PySide6.QtWidgets import QApplication, QWidget

    from mathix.editor.widgets import MarkdownEditor
    from mathix.ui.widgets.formula_popup import FormulaPopup
    from mathix.ui.widgets.formula_popup_controller import FormulaPopupController, _Source

    AVAILABLE = True
except ImportError:
    AVAILABLE = False


@unittest.skipUnless(AVAILABLE, "PySide6 and matplotlib are needed")
class TestFormulaPopup(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def test_a_drawable_formula_shows_an_image_inside_the_host(self) -> None:
        host = QWidget()
        host.resize(600, 400)
        popup = FormulaPopup(host)
        popup.show_formula(r"\frac{a}{b}", QRect(580, 20, 2, 18), color="#ebdbb2", font_size=14)
        self.assertFalse(popup.isHidden())
        self.assertFalse(popup._label.pixmap().isNull())
        self.assertTrue(host.rect().contains(popup.geometry()))

    def test_an_undrawable_formula_shows_the_raw_text(self) -> None:
        host = QWidget()
        host.resize(600, 400)
        popup = FormulaPopup(host)
        popup.show_formula(r"\notacommand{", QRect(10, 10, 2, 18), color="#ebdbb2", font_size=14)
        self.assertFalse(popup.isHidden())
        self.assertEqual(popup._label.text(), r"\notacommand{")

    def test_card_goes_above_the_line_when_there_is_no_room_below(self) -> None:
        host = QWidget()
        host.resize(600, 120)
        popup = FormulaPopup(host)
        anchor = QRect(10, 100, 2, 18)
        popup.show_formula(r"\frac{a}{b}", anchor, color="#ebdbb2", font_size=14)
        self.assertLess(popup.geometry().bottom(), anchor.top())

    def test_moving_the_cursor_starts_the_timer_and_typing_hides_the_card(self) -> None:
        editor = MarkdownEditor()
        controller = FormulaPopupController(editor, delay_ms=10_000)
        editor.setPlainText("a $x^2$ b")
        cursor = editor.textCursor()
        cursor.setPosition(4)
        editor.setTextCursor(cursor)
        self.assertTrue(controller._timer.isActive())
        controller.popup.show()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        editor.setTextCursor(cursor)
        editor.insertPlainText("!")
        self.assertTrue(controller.popup.isHidden())

    def test_turning_the_preview_off_hides_it_and_stops_the_timer(self) -> None:
        editor = MarkdownEditor()
        controller = FormulaPopupController(editor, delay_ms=10_000)
        controller._timer.start()
        controller.popup.show()
        controller.set_enabled(False)
        self.assertFalse(controller._timer.isActive())
        self.assertTrue(controller.popup.isHidden())
        cursor = editor.textCursor()
        cursor.setPosition(0)
        editor.setTextCursor(cursor)
        self.assertFalse(controller._timer.isActive())

    def test_resting_the_mouse_starts_the_hover_timer_and_leaving_stops_it(self) -> None:
        editor = MarkdownEditor()
        controller = FormulaPopupController(editor, hover_delay_ms=10_000)
        controller._on_pointer_moved(QPoint(30, 12))
        self.assertTrue(controller._hover_timer.isActive())
        controller._on_pointer_left()
        self.assertFalse(controller._hover_timer.isActive())

    def test_moving_the_mouse_hides_a_card_that_the_mouse_opened(self) -> None:
        editor = MarkdownEditor()
        controller = FormulaPopupController(editor, hover_delay_ms=10_000)
        controller.popup.show()
        controller._source = _Source.MOUSE  # where the pointer is over text depends on layout
        controller._on_pointer_moved(QPoint(40, 12))
        self.assertTrue(controller.popup.isHidden())

    def test_moving_the_mouse_keeps_a_card_that_the_text_cursor_opened(self) -> None:
        editor = MarkdownEditor()
        controller = FormulaPopupController(editor, hover_delay_ms=10_000)
        controller.popup.show()
        controller._source = _Source.CURSOR
        controller._on_pointer_moved(QPoint(40, 12))
        self.assertFalse(controller.popup.isHidden())

    def test_turning_the_preview_off_also_stops_the_hover(self) -> None:
        editor = MarkdownEditor()
        controller = FormulaPopupController(editor, hover_delay_ms=10_000)
        controller.set_enabled(False)
        controller._on_pointer_moved(QPoint(30, 12))
        self.assertFalse(controller._hover_timer.isActive())


if __name__ == "__main__":
    unittest.main()
