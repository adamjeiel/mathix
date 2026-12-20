# SPDX-License-Identifier: GPL-3.0-only
"""Tests for the Markdown line scanner (pure logic, no Qt)."""

from __future__ import annotations

import unittest

from mathix.editor.markdown.highlighting import (
    IN_APOSTROPHE_BLOCK,
    IN_CODE_BLOCK,
    IN_MATH_BLOCK,
    NORMAL,
    StyledSpan,
    block_kind,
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

    def test_images_have_their_own_style(self) -> None:
        self.assertEqual(styles("![](Anexos/a.png)"), [("image", "![](Anexos/a.png)")])
        self.assertEqual(
            styles("see ![fig](a%20b.png) and [doc](http://x.y)"),
            [("image", "![fig](a%20b.png)"), ("external_link", "[doc](http://x.y)")],
        )
        self.assertEqual(styles("`![](a.png)`"), [("code_inline", "`![](a.png)`")])

    def test_quote_marker_task_boxes_rules_and_tables(self) -> None:
        self.assertIn(("quote_marker", "> "), styles("> quoted"))
        self.assertIn(("quote_marker", "> > "), styles("> > deep"))
        self.assertIn(("task_box", "[ ]"), styles("- [ ] task"))
        self.assertIn(("task_done", "[x]"), styles("- [x] done"))
        self.assertNotIn("task_box", [s for s, _ in styles("- [ no")])
        for rule in ("---", "***", "___", "- - -"):
            self.assertEqual(styles(rule), [("hr", rule)], rule)
        self.assertEqual(styles("--"), [])
        # A table row is drawn in fixed-width letters (so the bars line up) with colored bars.
        self.assertEqual(
            styles("| a | b |"),
            [
                ("table_row", "| a | b |"),
                ("table_bar", "|"),
                ("table_bar", "|"),
                ("table_bar", "|"),
            ],
        )
        self.assertEqual(
            styles("|---|:--:|"),
            [("table_row", "|---|:--:|"), ("table_separator", "|---|:--:|")],
        )
        self.assertNotIn("table_row", [s for s, _ in styles("a | b without outer bars")])
        self.assertEqual(styles("a `|` b"), [("code_inline", "`|`")])

    def test_list_marker_and_quote(self) -> None:
        self.assertEqual(styles("- item"), [("list_marker", "-")])
        self.assertEqual(styles("1. item"), [("list_marker", "1.")])
        self.assertEqual(styles("> quoted")[0], ("quote", "> quoted"))

    def test_strikethrough(self) -> None:
        self.assertEqual(styles("~~old~~")[0], ("strike", "~~old~~"))

    def test_fenced_code_block_spans_lines(self) -> None:
        # A language Mathix does not color (text): the code is shown as it is, no Markdown in it.
        _, state = scan_line("```text", NORMAL)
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


class ApostropheCodeTests(unittest.TestCase):
    """'code' and ''' blocks work next to the usual backticks (no dead key on ABNT2)."""

    def test_apostrophes_make_inline_code_only_around_a_word_or_phrase(self) -> None:
        self.assertEqual(styles("use 'code' aqui"), [("code_inline", "'code'")])
        self.assertEqual(styles("'a'"), [("code_inline", "'a'")])
        self.assertEqual(styles("dois 'a' e 'b'"), [("code_inline", "'a'"), ("code_inline", "'b'")])
        self.assertEqual(styles("'$x$'"), [("code_inline", "'$x$'")])  # no math inside code

    def test_ordinary_apostrophes_stay_plain_text(self) -> None:
        for line in ("it's fine and don't", "d'água e l'été", "'  x'"):
            self.assertEqual(styles(line), [], line)

    def test_a_backtick_span_may_contain_apostrophes(self) -> None:
        self.assertEqual(styles("`it's` x"), [("code_inline", "`it's`")])

    def test_triple_apostrophes_open_and_close_a_block(self) -> None:
        spans, state = scan_line("'''python", NORMAL)
        self.assertEqual((spans[0].style, block_kind(state)), ("code_block", IN_APOSTROPHE_BLOCK))
        spans, state = scan_line("x = 'a'", state)
        self.assertEqual((spans[0].style, block_kind(state)), ("code_block", IN_APOSTROPHE_BLOCK))
        spans, state = scan_line("'''", state)
        self.assertEqual((spans[0].style, state), ("code_block", NORMAL))

    def test_each_fence_is_closed_only_by_its_own_kind(self) -> None:
        _, state = scan_line("```", NORMAL)
        _, state = scan_line("'''  # a docstring inside a backtick block", state)
        self.assertEqual(state, IN_CODE_BLOCK)
        _, state = scan_line("'''", NORMAL)
        _, state = scan_line("```", state)
        self.assertEqual(state, IN_APOSTROPHE_BLOCK)

    def test_one_line_apostrophe_fence_is_inline_code(self) -> None:
        self.assertEqual(scan_line("'''x = 1'''", NORMAL)[1], NORMAL)


def test_formula_finder_and_highlighter_share_the_inline_code_rule() -> None:
    from mathix.editor.markdown.highlighting import _CODE
    from mathix.math.latex.cursor import _CODE_SPAN

    assert _CODE.pattern == _CODE_SPAN.pattern
