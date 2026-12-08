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
from mathix.math.symbols import (
    MathSymbol,
    SymbolCatalog,
    SymbolCategory,
)

__all__ = [
    "InsertionResult",
    "MathSymbol",
    # Snippet insertion
    "MathWrapMode",
    "SymbolCatalog",
    # Symbol catalog
    "SymbolCategory",
    "calculate_symbol_insertion",
    "format_math_snippet",
    "wrap_selection_in_math",
]
