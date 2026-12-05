# SPDX-License-Identifier: GPL-3.0-only
"""Mathematics subsystem for Mathix.

This package handles LaTeX input, favorite-symbol definitions, and cursor
insertion. It is intentionally independent from the core domain layer so math
features can be tested and reused without touching business rules.
"""

from mathix.math.insertion import (
    InsertionResult,
    MathWrapMode,
    calculate_symbol_insertion,
    format_math_snippet,
    wrap_selection_in_math,
)
from mathix.math.latex import (
    ExtractedLaTeX,
    LaTeXKind,
    LaTeXValidationResult,
    extract_all_latex,
    normalize_latex,
    validate_latex_syntax,
)
from mathix.math.symbols import (
    MathSymbol,
    SymbolCatalog,
    SymbolCategory,
)

__all__ = [
    "ExtractedLaTeX",
    "InsertionResult",
    # LaTeX parsing
    "LaTeXKind",
    "LaTeXValidationResult",
    "MathSymbol",
    # Snippet insertion
    "MathWrapMode",
    "SymbolCatalog",
    # Symbol catalog
    "SymbolCategory",
    "calculate_symbol_insertion",
    "extract_all_latex",
    "format_math_snippet",
    "normalize_latex",
    "validate_latex_syntax",
    "wrap_selection_in_math",
]
