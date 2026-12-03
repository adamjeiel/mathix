# SPDX-License-Identifier: GPL-3.0-only
"""Mathematical symbols catalogue for the Mathix math toolbar.

This module provides the symbol definitions and catalog management for the
compact right-side math toolbar. It organizes symbols into categories (Greek
letters, calculus, algebra, relations, set theory, arrows, etc.), manages favorite
symbols, and provides LaTeX snippets for cursor insertion.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Sequence


class SymbolCategory(Enum):
    """Categories for organizing mathematical symbols in the UI."""

    GREEK = "greek"
    OPERATORS = "operators"
    RELATIONS = "relations"
    CALCULUS = "calculus"
    ALGEBRA = "algebra"
    SET_THEORY = "set_theory"
    ARROWS = "arrows"
    MISC = "misc"


@dataclass(frozen=True, slots=True)
class MathSymbol:
    """A mathematical symbol or expression template.

    Attributes:
        id: Unique identifier for the symbol.
        name: Human-readable identifier (e.g. "Alpha", "Fraction", "Integral").
        latex_snippet: The LaTeX code inserted into the editor.
        category: Category for grouping in the toolbar.
        display_label: Compact label or unicode symbol for button display.
        description: Tooltip or extended explanation for the user.
        is_favorite: Whether this symbol is pinned to the quick-access toolbar.
        cursor_offset: Optional relative cursor offset from the end of the snippet
            after insertion (e.g. -1 to place cursor inside `{}`).
    """

    id: uuid.UUID
    name: str
    latex_snippet: str
    category: SymbolCategory
    display_label: str
    description: str = ""
    is_favorite: bool = False
    cursor_offset: int = 0

    @staticmethod
    def create(  # noqa: PLR0913, PLR0917 - factory mirrors every dataclass field
        name: str,
        latex_snippet: str,
        category: SymbolCategory,
        display_label: str,
        description: str = "",
        is_favorite: bool = False,
        cursor_offset: int = 0,
        symbol_id: Optional[uuid.UUID] = None,
    ) -> MathSymbol:
        """Factory method for creating a MathSymbol."""
        return MathSymbol(
            id=symbol_id or uuid.uuid4(),
            name=name,
            latex_snippet=latex_snippet,
            category=category,
            display_label=display_label,
            description=description,
            is_favorite=is_favorite,
            cursor_offset=cursor_offset,
        )

    def toggle_favorite(self) -> MathSymbol:
        """Return a copy of the symbol with flipped favorite status."""
        return MathSymbol(
            id=self.id,
            name=self.name,
            latex_snippet=self.latex_snippet,
            category=self.category,
            display_label=self.display_label,
            description=self.description,
            is_favorite=not self.is_favorite,
            cursor_offset=self.cursor_offset,
        )


# ---------------------------------------------------------------------------
# Default Built-in Symbol Collection
# ---------------------------------------------------------------------------

_DEFAULT_SYMBOLS_DATA: list[tuple[str, str, SymbolCategory, str, str, bool, int]] = [
    # (Name, LaTeX Snippet, Category, Display Label, Description, Favorite, Cursor Offset)
    # Greek Letters
    ("Alpha", r"\alpha", SymbolCategory.GREEK, "α", "Greek letter alpha", True, 0),
    ("Beta", r"\beta", SymbolCategory.GREEK, "β", "Greek letter beta", True, 0),
    ("Gamma", r"\gamma", SymbolCategory.GREEK, "γ", "Greek letter gamma", False, 0),
    ("Delta", r"\delta", SymbolCategory.GREEK, "δ", "Greek letter delta", False, 0),
    ("Epsilon", r"\epsilon", SymbolCategory.GREEK, "ε", "Greek letter epsilon", False, 0),
    ("Theta", r"\theta", SymbolCategory.GREEK, "θ", "Greek letter theta", True, 0),
    ("Lambda", r"\lambda", SymbolCategory.GREEK, "λ", "Greek letter lambda", False, 0),
    ("Pi", r"\pi", SymbolCategory.GREEK, "π", "Greek letter pi", True, 0),
    ("Sigma", r"\sigma", SymbolCategory.GREEK, "σ", "Greek letter sigma", False, 0),
    ("Omega", r"\omega", SymbolCategory.GREEK, "ω", "Greek letter omega", False, 0),
    ("Delta Capital", r"\Delta", SymbolCategory.GREEK, "Δ", "Capital Greek letter Delta", False, 0),
    ("Sigma Capital", r"\Sigma", SymbolCategory.GREEK, "Σ", "Capital Greek letter Sigma", False, 0),
    ("Omega Capital", r"\Omega", SymbolCategory.GREEK, "Ω", "Capital Greek letter Omega", False, 0),
    # Calculus
    ("Fraction", r"\frac{}{}", SymbolCategory.CALCULUS, "a/b", "Fraction template", True, -3),
    ("Integral", r"\int", SymbolCategory.CALCULUS, "∫", "Indefinite integral", True, 0),
    (
        "Definite Integral",
        r"\int_{}^{}",
        SymbolCategory.CALCULUS,
        "∫ₐᵇ",
        "Definite integral",
        True,
        -3,
    ),
    ("Summation", r"\sum_{i=1}^{n}", SymbolCategory.CALCULUS, "∑", "Summation", True, 0),
    ("Product", r"\prod_{i=1}^{n}", SymbolCategory.CALCULUS, "∏", "Product", False, 0),
    ("Limit", r"\lim_{x \to 0}", SymbolCategory.CALCULUS, "lim", "Limit", True, 0),
    (
        "Partial Derivative",
        r"\frac{\partial }{\partial x}",
        SymbolCategory.CALCULUS,
        "∂/∂x",
        "Partial derivative",
        False,
        -13,
    ),
    ("Infinity", r"\infty", SymbolCategory.CALCULUS, "∞", "Infinity", True, 0),
    # Algebra & Structure
    ("Square Root", r"\sqrt{}", SymbolCategory.ALGEBRA, "√", "Square root", True, -1),
    ("N-th Root", r"\sqrt[]{}", SymbolCategory.ALGEBRA, "ⁿ√", "N-th root", False, -1),
    ("Power", "^{}", SymbolCategory.ALGEBRA, "xⁿ", "Superscript / Power", True, -1),
    ("Subscript", "_{}", SymbolCategory.ALGEBRA, "xₙ", "Subscript", True, -1),
    (
        "Matrix 2x2",
        "\\begin{matrix} a & b \\\\ c & d \\end{matrix}",
        SymbolCategory.ALGEBRA,
        "[M]",
        "2x2 Matrix",
        False,
        0,
    ),
    # Operators
    ("Plus-Minus", r"\pm", SymbolCategory.OPERATORS, "±", "Plus-minus", True, 0),
    ("Times", r"\times", SymbolCategory.OPERATORS, "×", "Multiplication times", True, 0),
    ("Divide", r"\div", SymbolCategory.OPERATORS, "÷", "Division symbol", False, 0),
    ("Dot Product", r"\cdot", SymbolCategory.OPERATORS, "·", "Center dot product", True, 0),
    # Relations
    ("Not Equal", r"\neq", SymbolCategory.RELATIONS, "≠", "Not equal to", True, 0),
    ("Less or Equal", r"\leq", SymbolCategory.RELATIONS, "≤", "Less than or equal to", True, 0),
    (
        "Greater or Equal",
        r"\geq",
        SymbolCategory.RELATIONS,
        "≥",
        "Greater than or equal to",
        True,
        0,
    ),
    (
        "Approximately",
        r"\approx",
        SymbolCategory.RELATIONS,
        "≈",
        "Approximately equal to",
        False,
        0,
    ),
    ("Proportional", r"\propto", SymbolCategory.RELATIONS, "∝", "Proportional to", False, 0),
    # Set Theory
    ("Element Of", r"\in", SymbolCategory.SET_THEORY, "∈", "Element of set", True, 0),
    (
        "Not Element Of",
        r"\notin",
        SymbolCategory.SET_THEORY,
        "∉",
        "Not an element of set",
        False,
        0,
    ),
    ("Subset", r"\subset", SymbolCategory.SET_THEORY, "⊂", "Subset of", False, 0),
    ("Union", r"\cup", SymbolCategory.SET_THEORY, "∪", "Set union", False, 0),
    ("Intersection", r"\cap", SymbolCategory.SET_THEORY, "∩", "Set intersection", False, 0),
    ("Empty Set", r"\emptyset", SymbolCategory.SET_THEORY, "∅", "Empty set", False, 0),
    ("Real Numbers", r"\mathbb{R}", SymbolCategory.SET_THEORY, "ℝ", "Set of real numbers", True, 0),
    (
        "Complex Numbers",
        r"\mathbb{C}",
        SymbolCategory.SET_THEORY,
        "ℂ",
        "Set of complex numbers",
        False,
        0,
    ),
    (
        "Natural Numbers",
        r"\mathbb{N}",
        SymbolCategory.SET_THEORY,
        "ℕ",
        "Set of natural numbers",
        False,
        0,
    ),
    # Arrows
    ("Right Arrow", r"\rightarrow", SymbolCategory.ARROWS, "→", "Right arrow", True, 0),
    ("Left Arrow", r"\leftarrow", SymbolCategory.ARROWS, "←", "Left arrow", False, 0),
    ("Implies", r"\Rightarrow", SymbolCategory.ARROWS, "⇒", "Logical implication", True, 0),
    (
        "If and Only If",
        r"\Leftrightarrow",
        SymbolCategory.ARROWS,
        "⇔",
        "Logical equivalence",
        False,
        0,
    ),
    # Misc
    ("For All", r"\forall", SymbolCategory.MISC, "∀", "Universal quantifier for all", False, 0),
    ("Exists", r"\exists", SymbolCategory.MISC, "∃", "Existential quantifier exists", False, 0),
    ("Therefore", r"\therefore", SymbolCategory.MISC, "∴", "Therefore symbol", False, 0),
]


class SymbolCatalog:
    """Manager for mathematical symbols, categories, and quick-access favorites."""

    def __init__(self, symbols: Optional[Sequence[MathSymbol]] = None) -> None:
        """Initialize the catalog with custom symbols or standard built-in defaults."""
        if symbols is not None:
            self._symbols: dict[uuid.UUID, MathSymbol] = {s.id: s for s in symbols}
        else:
            self._symbols = self._load_default_symbols()

    def _load_default_symbols(self) -> dict[uuid.UUID, MathSymbol]:
        """Load default built-in mathematical symbols."""
        catalog = {}
        for name, snippet, category, label, desc, is_fav, offset in _DEFAULT_SYMBOLS_DATA:
            sym = MathSymbol.create(
                name=name,
                latex_snippet=snippet,
                category=category,
                display_label=label,
                description=desc,
                is_favorite=is_fav,
                cursor_offset=offset,
            )
            catalog[sym.id] = sym
        return catalog

    def get_symbol(self, symbol_id: uuid.UUID) -> Optional[MathSymbol]:
        """Retrieve a symbol by its ID."""
        return self._symbols.get(symbol_id)

    def list_all(self) -> list[MathSymbol]:
        """Return all registered symbols."""
        return list(self._symbols.values())

    def get_favorites(self) -> list[MathSymbol]:
        """Return symbols pinned as favorites for the compact toolbar."""
        return [s for s in self._symbols.values() if s.is_favorite]

    def get_by_category(self, category: SymbolCategory) -> list[MathSymbol]:
        """Return all symbols belonging to a specific category."""
        return [s for s in self._symbols.values() if s.category == category]

    def search_symbols(self, query: str) -> list[MathSymbol]:
        """Search symbols by name, description, or LaTeX snippet (case-insensitive)."""
        q = query.strip().lower()
        if not q:
            return []
        results = []
        for s in self._symbols.values():
            if q in s.name.lower() or q in s.description.lower() or q in s.latex_snippet.lower():
                results.append(s)
        return results

    def toggle_favorite(self, symbol_id: uuid.UUID) -> Optional[MathSymbol]:
        """Toggle favorite status of a symbol."""
        sym = self._symbols.get(symbol_id)
        if sym is None:
            return None
        updated = sym.toggle_favorite()
        self._symbols[symbol_id] = updated
        return updated
