# SPDX-License-Identifier: GPL-3.0-only
"""Status bar texts (no Qt needed)."""

from __future__ import annotations

import unittest
from pathlib import Path

from mathix.ui.themes.tokens import GRUVBOX_DARK_TOKENS as T
from mathix.ui.widgets.status_text import (
    NO_NOTE_TEXT,
    SaveState,
    count_words,
    display_path,
    format_cursor,
    format_words,
    save_badge,
)


class TestStatusText(unittest.TestCase):
    def test_count_words(self) -> None:
        self.assertEqual(count_words(""), 0)
        self.assertEqual(count_words("   \n\t "), 0)
        self.assertEqual(count_words("one"), 1)
        self.assertEqual(count_words("Seja $f(x) = x^2$ uma\nfunção"), 6)

    def test_word_label_has_correct_plural(self) -> None:
        self.assertEqual(format_words(0), "0 words")
        self.assertEqual(format_words(1), "1 word")
        self.assertEqual(format_words(2), "2 words")

    def test_cursor_label(self) -> None:
        self.assertEqual(format_cursor(3, 14), "Ln 3, Col 14")

    def test_path_is_shown_relative_to_the_library(self) -> None:
        root = Path("/home/u/Notes")
        self.assertEqual(display_path(root / "Calculus" / "Limits.md", root), "Calculus/Limits.md")

    def test_path_without_note_or_outside_library(self) -> None:
        self.assertEqual(display_path(None, Path("/x")), NO_NOTE_TEXT)
        self.assertEqual(display_path(Path("/tmp/a.md"), Path("/home/u/Notes")), "a.md")
        self.assertEqual(display_path(Path("/tmp/a.md"), None), "a.md")

    def test_save_badge_has_state_name_and_color(self) -> None:
        self.assertIn("Saved", save_badge(SaveState.SAVED))
        self.assertIn(T.success, save_badge(SaveState.SAVED))
        self.assertIn(T.accent, save_badge(SaveState.EDITING))
        self.assertIn("Not saved", save_badge(SaveState.FAILED))
        self.assertIn(T.danger, save_badge(SaveState.FAILED))


if __name__ == "__main__":
    unittest.main()
