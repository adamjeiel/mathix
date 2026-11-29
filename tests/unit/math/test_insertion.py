# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for LaTeX snippet formatting and insertion calculation."""

from __future__ import annotations

import unittest

from mathix.math.insertion import (
    MathWrapMode,
    calculate_symbol_insertion,
    format_math_snippet,
    wrap_selection_in_math,
)
from mathix.math.symbols import MathSymbol, SymbolCategory


class TestFormatMathSnippet(unittest.TestCase):
    def test_format_raw(self):
        """RAW mode must return the LaTeX snippet as-is."""
        formatted = format_math_snippet(r"\alpha", wrap_mode=MathWrapMode.RAW)
        self.assertEqual(formatted, r"\alpha")

    def test_format_inline(self):
        """INLINE mode must wrap snippet in single dollars."""
        formatted = format_math_snippet(r"\alpha", wrap_mode=MathWrapMode.INLINE)
        self.assertEqual(formatted, r"$\alpha$")

    def test_format_block(self):
        """BLOCK mode must wrap snippet in double dollars with newlines."""
        formatted = format_math_snippet(r"\int_0^1 x dx", wrap_mode=MathWrapMode.BLOCK)
        self.assertEqual(formatted, "$$\n\\int_0^1 x dx\n$$")

    def test_injects_selected_text_into_empty_braces(self):
        """Selected text must be placed inside the first empty brace pair {}."""
        snippet = r"\frac{}{}"
        formatted = format_math_snippet(snippet, wrap_mode=MathWrapMode.RAW, selected_text="1 + x")
        self.assertEqual(formatted, r"\frac{1 + x}{}")


class TestCalculateSymbolInsertion(unittest.TestCase):
    def test_fraction_insertion_raw(self):
        """Fraction symbol in RAW mode with offset -3 must place cursor inside numerator."""
        sym = MathSymbol.create(
            name="Fraction",
            latex_snippet=r"\frac{}{}",
            category=SymbolCategory.CALCULUS,
            display_label="a/b",
            cursor_offset=-3,
        )
        res = calculate_symbol_insertion(sym, wrap_mode=MathWrapMode.RAW)
        self.assertEqual(res.text_to_insert, r"\frac{}{}")
        self.assertEqual(res.cursor_offset_from_end, -3)

    def test_fraction_insertion_inline(self):
        """Fraction symbol in INLINE mode must adjust cursor offset for closing $."""
        sym = MathSymbol.create(
            name="Fraction",
            latex_snippet=r"\frac{}{}",
            category=SymbolCategory.CALCULUS,
            display_label="a/b",
            cursor_offset=-3,
        )
        res = calculate_symbol_insertion(sym, wrap_mode=MathWrapMode.INLINE)
        self.assertEqual(res.text_to_insert, r"$\frac{}{}$")
        self.assertEqual(res.cursor_offset_from_end, -4)  # -3 - 1 for closing $


class TestWrapSelectionInMath(unittest.TestCase):
    def test_wrap_selection_inline(self):
        """wrap_selection_in_math must wrap selected text in inline dollars."""
        res = wrap_selection_in_math("E = mc^2", is_block=False)
        self.assertEqual(res.text_to_insert, "$E = mc^2$")
        self.assertTrue(res.was_selection_wrapped)

    def test_wrap_selection_block(self):
        """wrap_selection_in_math must wrap selected text in block dollars."""
        res = wrap_selection_in_math("a^2 + b^2 = c^2", is_block=True)
        self.assertEqual(res.text_to_insert, "$$\na^2 + b^2 = c^2\n$$")
        self.assertTrue(res.was_selection_wrapped)
