# SPDX-License-Identifier: GPL-3.0-only
"""The Markdown reference must tell the truth about what the editor does."""

from __future__ import annotations

import unittest

from mathix.editor.markdown.cheatsheet import CHEAT_SHEET
from mathix.editor.markdown.highlighting import NORMAL, scan_line
from mathix.ui.widgets.cheatsheet_html import cheatsheet_html

ENTRIES = [entry for section in CHEAT_SHEET for entry in section.entries]


class TestCheatSheet(unittest.TestCase):
    def test_every_styled_example_really_gets_that_style(self) -> None:
        checked = 0
        for entry in ENTRIES:
            if entry.style is None:
                continue
            spans, _state = scan_line(entry.sample, NORMAL)
            self.assertIn(entry.style, {span.style for span in spans}, entry.name)
            checked += 1
        self.assertGreaterEqual(checked, 12)

    def test_unstyled_entries_are_really_unstyled(self) -> None:
        """Entries without a style promise nothing: if Mathix starts styling them, update."""
        for entry in ENTRIES:
            if entry.style is None and entry.name == "Formula parts":
                continue
            if entry.style is None:
                first_line = entry.syntax.splitlines()[0]
                if first_line.startswith(("Ctrl", "F2", "Del")):
                    continue
                self.assertEqual(scan_line(first_line, NORMAL)[0], [], entry.name)

    def test_the_essentials_are_listed(self) -> None:
        names = {entry.name for entry in ENTRIES}
        for wanted in (
            "Bold",
            "Italic",
            "Bold and italic",
            "Heading",
            "Bulleted list",
            "Numbered list",
            "Web link",
            "Formula in a line",
        ):
            self.assertIn(wanted, names)

    def test_names_are_unique_and_filled_in(self) -> None:
        names = [entry.name for entry in ENTRIES]
        self.assertEqual(len(names), len(set(names)))
        for entry in ENTRIES:
            self.assertTrue(entry.name and entry.syntax, entry)


class TestCheatSheetHtml(unittest.TestCase):
    def setUp(self) -> None:
        self.html = cheatsheet_html()

    def test_every_section_and_entry_appears(self) -> None:
        for section in CHEAT_SHEET:
            self.assertIn(section.title, self.html)
        for entry in ENTRIES:
            self.assertIn(entry.name, self.html)

    def test_syntax_is_shown_literally_not_interpreted(self) -> None:
        self.assertIn("**text**", self.html)
        self.assertIn("&gt;&nbsp;quoted&nbsp;text", self.html)  # "> quoted text", escaped
        self.assertIn("```<br>code<br>```", self.html)  # line breaks inside one entry

    def test_no_raw_angle_brackets_from_user_syntax(self) -> None:
        # Every "<" in the output must start a tag we wrote, never come from syntax.
        self.assertNotIn("<text", self.html)
        self.assertNotIn("<script", self.html)

    def test_balanced_tables(self) -> None:
        self.assertEqual(self.html.count("<table"), self.html.count("</table>"))
        self.assertEqual(self.html.count("<tr>"), self.html.count("</tr>"))


if __name__ == "__main__":
    unittest.main()
