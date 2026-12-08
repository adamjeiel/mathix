# SPDX-License-Identifier: GPL-3.0-only
"""LaTeX handling for Mathix.

Modules here recognize, validate, and prepare LaTeX expressions for fully offline
rendering.
"""

from mathix.math.latex.cursor import FormulaSpan, find_formula_at, index_to_utf16, utf16_to_index

__all__ = [
    "FormulaSpan",
    "find_formula_at",
    "index_to_utf16",
    "utf16_to_index",
]
