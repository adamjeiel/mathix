# SPDX-License-Identifier: GPL-3.0-only
"""The editor can justify its text, and the choice is a saved setting."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from mathix.editor.widgets import MarkdownEditor

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False

from mathix.platform.settings import Settings, settings_from_dict, settings_to_dict


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestEditorJustify(unittest.TestCase):
    def setUp(self) -> None:
        QApplication.instance() or QApplication(sys.argv)
        self.editor = MarkdownEditor()
        self.editor.resize(300, 200)
        self.editor.setPlainText("palavra " * 40)
        self.editor.show()

    def tearDown(self) -> None:
        self.editor.close()
        self.editor.deleteLater()

    def _line_alignment(self) -> Qt.AlignmentFlag:
        """What the first line of the note is actually laid out with."""
        return self.editor.document().firstBlock().layout().textOption().alignment()

    def test_left_aligned_by_default(self) -> None:
        self.assertFalse(self.editor.is_justified())
        self.assertFalse(self._line_alignment() & Qt.AlignmentFlag.AlignJustify)

    def test_can_be_turned_on_and_off(self) -> None:
        self.editor.set_justified(True)
        self.assertTrue(self.editor.is_justified())
        self.assertTrue(self._line_alignment() & Qt.AlignmentFlag.AlignJustify)
        self.editor.set_justified(False)
        self.assertFalse(self.editor.is_justified())
        self.assertFalse(self._line_alignment() & Qt.AlignmentFlag.AlignJustify)

    def test_it_never_changes_the_text_or_the_undo_history(self) -> None:
        before = self.editor.toPlainText()
        self.editor.document().clearUndoRedoStacks()
        self.editor.set_justified(True)
        self.assertEqual(self.editor.toPlainText(), before)
        self.assertFalse(self.editor.document().isUndoAvailable())

    def test_stays_on_for_a_note_opened_afterwards(self) -> None:
        self.editor.set_justified(True)
        self.editor.setPlainText("outra nota " * 40)
        self.assertTrue(self._line_alignment() & Qt.AlignmentFlag.AlignJustify)


class TestJustifySetting(unittest.TestCase):
    def test_on_by_default(self) -> None:
        self.assertTrue(Settings().justify_text)  # on by default; the setting is an opt-out

    def test_round_trip(self) -> None:
        saved = settings_to_dict(Settings(justify_text=False))
        self.assertFalse(settings_from_dict(saved).justify_text)

    def test_a_wrong_type_falls_back_to_the_default(self) -> None:
        self.assertTrue(settings_from_dict({"justify_text": "yes"}).justify_text)


if __name__ == "__main__":
    unittest.main()
