# SPDX-License-Identifier: GPL-3.0-only
"""LaTeX handling for Mathix.

Modules here recognize, validate, and prepare LaTeX expressions for fully offline
rendering.
"""

from mathix.math.latex.cursor import FormulaSpan, find_formula_at, index_to_utf16, utf16_to_index
from mathix.math.latex.parser import (
    ExtractedLaTeX,
    LaTeXKind,
    LaTeXValidationResult,
    extract_all_latex,
    normalize_latex,
    validate_latex_syntax,
)

__all__ = [
    "ExtractedLaTeX",
    "FormulaSpan",
    "LaTeXKind",
    "LaTeXValidationResult",
    "extract_all_latex",
    "find_formula_at",
    "index_to_utf16",
    "normalize_latex",
    "utf16_to_index",
    "validate_latex_syntax",
]
