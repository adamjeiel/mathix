# SPDX-License-Identifier: GPL-3.0-only
"""LaTeX handling for Mathix.

Modules here recognize, validate, and prepare LaTeX expressions for fully offline
rendering.
"""

from mathix.math.latex.parser import (
    ExtractedLaTeX,
    LaTeXKind,
    LaTeXValidationResult,
    extract_all_latex,
    normalize_latex,
    validate_latex_syntax,
)

__all__ = [
    "LaTeXKind",
    "LaTeXValidationResult",
    "ExtractedLaTeX",
    "validate_latex_syntax",
    "normalize_latex",
    "extract_all_latex",
]
