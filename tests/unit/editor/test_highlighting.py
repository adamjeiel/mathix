# SPDX-License-Identifier: GPL-3.0-only
"""Tests for the Markdown line scanner (pure logic, no Qt)."""

from __future__ import annotations

import unittest

from mathix.editor.markdown.highlighting import (
    IN_CODE_BLOCK,
    IN_MATH_BLOCK,
    NORMAL,
    StyledSpan,
    scan_line,
)


def styles(text: str, state: int = NORMAL) -> list[tuple[str, str]]:
    """(style, covered text) pairs, easier to read in assertions."""
    spans, _ = scan_line(text, state)
    return [(s.style, text[s.start : s.start + s.length]) for s in spans]


class TestScanLine(unittest.TestCase):
    def test_headings_by_level(self) -> None:
        self.assertEqual(styles("# Title"), [("h1", "# Title")])
        self.assertEqual(styles("### Sub"), [("h3", "### Sub")])
        self.assertEqual(styles("#hashtag"), [])  # needs a space after the #

    def test_bold_and_dimmed_markers(self) -> None:
        self.assertEqual(
            styles("a **bold** b"),
            [("bold", "**bold**"), ("marker", "**"), ("marker", "**")],
        )

    def test_italic_star_and_underscore(self) -> None:
        self.assertEqual(styles("an *it* here")[0], ("italic", "*it*"))
        self.assertEqual(styles("an _it_ here")[0], ("italic", "_it_"))

    def test_underscore_inside_words_is_not_italic(self) -> None:
        self.assertEqual(styles("snake_case_name"), [])

    def test_bold_italic_is_one_style(self) -> None:
        self.assertEqual(styles("***both***")[0], ("bold_italic", "***both***"))
        self.assertNotIn("bold", [s for s, _ in styles("***both***")])

    def test_italic_inside_bold_is_allowed(self) -> None:
        found = [s for s, _ in styles("**bold *it* bold**")]
        self.assertIn("bold", found)
        self.assertIn("italic", found)

    def test_inline_math(self) -> None:
        self.assertEqual(styles("so $x^2 + 1$ holds")[0], ("math_inline", "$x^2 + 1$"))

    def test_prices_are_not_math(self) -> None:
        self.assertEqual(styles("it costs $5 and $10 total"), [])

    def test_display_math_on_one_line(self) -> None:
        self.assertEqual(styles("$$ a = b $$")[0], ("math_inline", "$$ a = b $$"))

    def test_nothing_is_interpreted_inside_math_or_code(self) -> None:
        self.assertEqual(styles("$a*b*c$"), [("math_inline", "$a*b*c$")])
        self.assertEqual(styles("`**x**`"), [("code_inline", "`**x**`")])

    def test_links(self) -> None:
        self.assertEqual(styles("see [[Limits]]"), [("link", "[[Limits]]")])
        self.assertEqual(styles("[doc](http://x.y)"), [("external_link", "[doc](http://x.y)")])

    def test_list_marker_and_quote(self) -> None:
        self.assertEqual(styles("- item"), [("list_marker", "-")])
        self.assertEqual(styles("1. item"), [("list_marker", "1.")])
        self.assertEqual(styles("> quoted")[0], ("quote", "> quoted"))

    def test_strikethrough(self) -> None:
        self.assertEqual(styles("~~old~~")[0], ("strike", "~~old~~"))

    def test_fenced_code_block_spans_lines(self) -> None:
        _, state = scan_line("```python", NORMAL)
        self.assertEqual(state, IN_CODE_BLOCK)
        spans, state = scan_line("x = **1**", state)
        self.assertEqual(spans, [StyledSpan(0, 9, "code_block")])
        self.assertEqual(state, IN_CODE_BLOCK)
        _, state = scan_line("```", state)
        self.assertEqual(state, NORMAL)

    def test_math_block_spans_lines(self) -> None:
        _, state = scan_line("$$", NORMAL)
        self.assertEqual(state, IN_MATH_BLOCK)
        spans, state = scan_line(r"\int_0^1 x\,dx", state)
        self.assertEqual(spans[0].style, "math_block")
        self.assertEqual(state, IN_MATH_BLOCK)
        _, state = scan_line("$$", state)
        self.assertEqual(state, NORMAL)

    def test_empty_line(self) -> None:
        self.assertEqual(scan_line("", NORMAL), ([], NORMAL))


if __name__ == "__main__":
    unittest.main()
