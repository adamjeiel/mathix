# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for Markdown parsing utilities."""

from __future__ import annotations

import unittest

from mathix.editor.markdown import (
    HeadingLevel,
    extract_headings,
    extract_internal_links,
    extract_math_expressions,
    extract_bold_text,
    extract_list_items,
    extract_external_links,
    resolve_internal_link_target,
    strip_markdown_formatting,
    ParsedHeading,
    InternalLink,
    MathExpression,
)


class TestExtractHeadings(unittest.TestCase):
    def test_single_heading(self):
        text = "# Hello World"
        headings = extract_headings(text)
        self.assertEqual(len(headings), 1)
        self.assertEqual(headings[0].level, HeadingLevel.H1)
        self.assertEqual(headings[0].text, "Hello World")
        self.assertEqual(headings[0].line_number, 1)

    def test_multiple_levels(self):
        text = "# H1\n## H2\n### H3\n#### H4\n##### H5\n###### H6"
        headings = extract_headings(text)
        self.assertEqual(len(headings), 6)
        for i, h in enumerate(headings):
            self.assertEqual(h.level, HeadingLevel(i + 1))

    def test_heading_with_extra_spaces(self):
        text = "##   Spaced Heading   "
        headings = extract_headings(text)
        self.assertEqual(headings[0].text, "Spaced Heading")

    def test_no_headings(self):
        text = "Just plain text\nwith multiple lines"
        self.assertEqual(extract_headings(text), [])

    def test_heading_in_middle(self):
        text = "Paragraph\n\n## Middle Heading\n\nMore text"
        headings = extract_headings(text)
        self.assertEqual(len(headings), 1)
        self.assertEqual(headings[0].line_number, 3)


class TestExtractInternalLinks(unittest.TestCase):
    def test_simple_link(self):
        text = "See [[My Note]] for details."
        links = extract_internal_links(text)
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].target, "My Note")
        self.assertEqual(links[0].raw_text, "[[My Note]]")

    def test_multiple_links(self):
        text = "[[Note A]] and [[Note B]]"
        links = extract_internal_links(text)
        self.assertEqual(len(links), 2)
        self.assertEqual(links[0].target, "Note A")
        self.assertEqual(links[1].target, "Note B")

    def test_link_with_special_chars(self):
        text = "[[Note with 'quotes' & symbols]]"
        links = extract_internal_links(text)
        self.assertEqual(links[0].target, "Note with 'quotes' & symbols")

    def test_multiline_links(self):
        text = "Line 1\n[[Note on line 2]]\nLine 3"
        links = extract_internal_links(text)
        self.assertEqual(links[0].line_number, 2)

    def test_no_links(self):
        text = "No internal links here."
        self.assertEqual(extract_internal_links(text), [])


class TestExtractMathExpressions(unittest.TestCase):
    def test_block_math(self):
        text = "Here is math:\n$$E = mc^2$$\nDone."
        exprs = extract_math_expressions(text)
        self.assertEqual(len(exprs), 1)
        self.assertTrue(exprs[0].is_block)
        self.assertEqual(exprs[0].latex, "E = mc^2")

    def test_inline_math(self):
        text = "The value is $x = 5$."
        exprs = extract_math_expressions(text)
        self.assertEqual(len(exprs), 1)
        self.assertFalse(exprs[0].is_block)
        self.assertEqual(exprs[0].latex, "x = 5")

    def test_mixed_math(self):
        text = "$$block$$ and $inline$"
        exprs = extract_math_expressions(text)
        self.assertEqual(len(exprs), 2)
        self.assertTrue(exprs[0].is_block)
        self.assertFalse(exprs[1].is_block)

    def test_multiline_block_math(self):
        text = "$$\n\\int_0^1 x dx\n$$"
        exprs = extract_math_expressions(text)
        self.assertEqual(len(exprs), 1)
        self.assertTrue(exprs[0].is_block)
        self.assertIn("int_0^1", exprs[0].latex)

    def test_escaped_dollar_not_math(self):
        text = "Price is \\$100, not math."
        # Our regex doesn't handle escaped dollars, but it shouldn't match
        # because we require non-$ before and after
        exprs = extract_math_expressions(text)
        # The pattern might match $100$ if not careful - let's verify
        # Actually our pattern uses negative lookbehind/lookahead
        self.assertEqual(len(exprs), 0)

    def test_no_math(self):
        text = "Just text with $ sign but not closed"
        exprs = extract_math_expressions(text)
        self.assertEqual(len(exprs), 0)


class TestExtractBoldText(unittest.TestCase):
    def test_double_asterisk(self):
        text = "This is **bold** text."
        bold = extract_bold_text(text)
        self.assertEqual(len(bold), 1)
        self.assertEqual(bold[0][0], "bold")

    def test_double_underscore(self):
        text = "This is __bold__ text."
        bold = extract_bold_text(text)
        self.assertEqual(len(bold), 1)
        self.assertEqual(bold[0][0], "bold")

    def test_multiple_bold(self):
        text = "**First** and **second**"
        bold = extract_bold_text(text)
        self.assertEqual(len(bold), 2)
        self.assertEqual(bold[0][0], "First")
        self.assertEqual(bold[1][0], "second")


class TestExtractListItems(unittest.TestCase):
    def test_unordered_dash(self):
        text = "- Item 1\n- Item 2"
        items = extract_list_items(text)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0][0], "Item 1")
        self.assertFalse(items[0][2])  # not ordered

    def test_unordered_asterisk(self):
        text = "* Item A"
        items = extract_list_items(text)
        self.assertEqual(items[0][0], "Item A")

    def test_ordered(self):
        text = "1. First\n2. Second"
        items = extract_list_items(text)
        self.assertEqual(len(items), 2)
        self.assertTrue(items[0][2])  # ordered
        self.assertTrue(items[1][2])

    def test_mixed_lists(self):
        text = "- Unordered\n1. Ordered"
        items = extract_list_items(text)
        self.assertEqual(len(items), 2)
        self.assertFalse(items[0][2])
        self.assertTrue(items[1][2])


class TestExtractExternalLinks(unittest.TestCase):
    def test_simple_link(self):
        text = "See [Google](https://google.com)."
        links = extract_external_links(text)
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0][0], "Google")
        self.assertEqual(links[0][1], "https://google.com")

    def test_multiple_links(self):
        text = "[A](url1) and [B](url2)"
        links = extract_external_links(text)
        self.assertEqual(len(links), 2)


class TestResolveInternalLinkTarget(unittest.TestCase):
    def test_exact_match(self):
        notes = {"my note": "uuid-1", "other": "uuid-2"}
        result = resolve_internal_link_target("My Note", notes)
        self.assertEqual(result, "uuid-1")

    def test_case_insensitive(self):
        notes = {"my note": "uuid-1"}
        result = resolve_internal_link_target("MY NOTE", notes)
        self.assertEqual(result, "uuid-1")

    def test_not_found(self):
        notes = {"existing": "uuid-1"}
        result = resolve_internal_link_target("Missing", notes)
        self.assertIsNone(result)

    def test_whitespace_trim(self):
        notes = {"note": "uuid-1"}
        result = resolve_internal_link_target("  note  ", notes)
        self.assertEqual(result, "uuid-1")


class TestStripMarkdownFormatting(unittest.TestCase):
    def test_strips_bold(self):
        text = "**bold** text"
        result = strip_markdown_formatting(text)
        self.assertEqual(result, "bold text")

    def test_strips_internal_links(self):
        text = "See [[Note Name]]"
        result = strip_markdown_formatting(text)
        self.assertEqual(result, "See Note Name")

    def test_strips_external_links(self):
        text = "[Link](url)"
        result = strip_markdown_formatting(text)
        self.assertEqual(result, "Link")

    def test_strips_math(self):
        text = "$x$ and $$y$$"
        result = strip_markdown_formatting(text)
        self.assertEqual(result, "x and y")

    def test_strips_headings(self):
        text = "# Heading"
        result = strip_markdown_formatting(text)
        self.assertEqual(result, "Heading")