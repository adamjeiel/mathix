# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for LaTeX syntax validation, normalization, and extraction."""

from __future__ import annotations

import unittest

from mathix.math.latex import (
    LaTeXKind,
    extract_all_latex,
    normalize_latex,
    validate_latex_syntax,
)


class TestValidateLaTeXSyntax(unittest.TestCase):
    def test_valid_simple_expression(self):
        """Simple valid expressions must pass validation."""
        result = validate_latex_syntax(r"x^2 + y^2 = z^2")
        self.assertTrue(result.is_valid)

    def test_valid_braces_and_brackets(self):
        """Valid nested braces and brackets must pass validation."""
        result = validate_latex_syntax(r"\frac{1}{2} + [a + b]")
        self.assertTrue(result.is_valid)

    def test_unmatched_closing_brace(self):
        """Unmatched closing brace must fail validation."""
        result = validate_latex_syntax(r"\frac{1}{2}}")
        self.assertFalse(result.is_valid)
        self.assertIn("Unmatched closing brace", result.error_message)

    def test_unclosed_brace(self):
        """Unclosed opening brace must fail validation."""
        result = validate_latex_syntax(r"\frac{1}{2")
        self.assertFalse(result.is_valid)
        self.assertIn("Unclosed brace", result.error_message)

    def test_escaped_braces_are_ignored(self):
        """Escaped braces \\{ and \\} must not affect brace depth count."""
        result = validate_latex_syntax(r"\{ x \mid x > 0 \}")
        self.assertTrue(result.is_valid)

    def test_unclosed_bracket(self):
        """Unclosed bracket must fail validation."""
        result = validate_latex_syntax(r"\sqrt[3{x}")
        self.assertFalse(result.is_valid)

    def test_matched_environment(self):
        """Matched begin/end environments must pass validation."""
        latex = r"\begin{matrix} a & b \\ c & d \end{matrix}"
        result = validate_latex_syntax(latex)
        self.assertTrue(result.is_valid)

    def test_mismatched_environment(self):
        """Mismatched begin/end environments must fail validation."""
        latex = r"\begin{matrix} a & b \end{align}"
        result = validate_latex_syntax(latex)
        self.assertFalse(result.is_valid)
        self.assertIn("Environment mismatch", result.error_message)

    def test_unclosed_environment(self):
        """Unclosed environment must fail validation."""
        latex = r"\begin{matrix} a & b"
        result = validate_latex_syntax(latex)
        self.assertFalse(result.is_valid)
        self.assertIn("Unclosed environment", result.error_message)


class TestNormalizeLaTeX(unittest.TestCase):
    def test_strips_outer_single_dollars(self):
        """normalize_latex must strip outer single $ delimiters."""
        self.assertEqual(normalize_latex("$x + y$"), "x + y")

    def test_strips_outer_double_dollars(self):
        """normalize_latex must strip outer $$ delimiters."""
        self.assertEqual(normalize_latex("$$ E = mc^2 $$"), "E = mc^2")

    def test_strips_outer_bracket_delimiters(self):
        """normalize_latex must strip outer \\[...] delimiters."""
        self.assertEqual(normalize_latex(r"\[ a^2 + b^2 \]"), "a^2 + b^2")

    def test_block_normalization_preserves_lines(self):
        """Block normalization must preserve multi-line structures cleanly."""
        input_text = "$$\n  \\int_0^1 x dx  \n$$"
        normalized = normalize_latex(input_text, is_block=True)
        self.assertEqual(normalized, "\\int_0^1 x dx")


class TestExtractAllLaTeX(unittest.TestCase):
    def test_extract_inline_and_block_math(self):
        """extract_all_latex must identify inline and block expressions in text."""
        text = "Formula $a + b$ and block:\n$$\n\\sum x_i\n$$\nEnd."
        extracted = extract_all_latex(text)
        self.assertEqual(len(extracted), 2)

        self.assertEqual(extracted[0].kind, LaTeXKind.INLINE)
        self.assertEqual(extracted[0].latex, "a + b")

        self.assertEqual(extracted[1].kind, LaTeXKind.BLOCK)
        self.assertEqual(extracted[1].latex, "\\sum x_i")

    def test_extract_brackets_syntax(self):
        """extract_all_latex must recognize \\[...] syntax as block math."""
        text = r"Equation: \[ E = mc^2 \]"
        extracted = extract_all_latex(text)
        self.assertEqual(len(extracted), 1)
        self.assertEqual(extracted[0].kind, LaTeXKind.BLOCK)
        self.assertEqual(extracted[0].latex, "E = mc^2")
