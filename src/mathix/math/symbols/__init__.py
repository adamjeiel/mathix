# SPDX-License-Identifier: GPL-3.0-only
"""Favorite mathematical symbols for Mathix.

This package defines the symbol catalogue used by the compact math toolbar,
including the LaTeX text each symbol inserts at the cursor.
"""

from mathix.math.symbols.catalog import (
    MathSymbol,
    SymbolCatalog,
    SymbolCategory,
)

__all__ = [
    "SymbolCategory",
    "MathSymbol",
    "SymbolCatalog",
]
