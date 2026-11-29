# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for the mathematical symbol catalogue and categories."""

from __future__ import annotations

import unittest
from uuid import uuid4

from mathix.math.symbols import (
    MathSymbol,
    SymbolCatalog,
    SymbolCategory,
)


class TestMathSymbol(unittest.TestCase):
    def test_create_symbol(self):
        """MathSymbol.create must set fields and generate UUID if omitted."""
        sym = MathSymbol.create(
            name="Alpha",
            latex_snippet=r"\alpha",
            category=SymbolCategory.GREEK,
            display_label="α",
        )
        self.assertIsNotNone(sym.id)
        self.assertEqual(sym.name, "Alpha")
        self.assertEqual(sym.latex_snippet, r"\alpha")
        self.assertEqual(sym.category, SymbolCategory.GREEK)
        self.assertFalse(sym.is_favorite)

    def test_toggle_favorite(self):
        """toggle_favorite must return a new instance with flipped status."""
        sym = MathSymbol.create(
            name="Beta",
            latex_snippet=r"\beta",
            category=SymbolCategory.GREEK,
            display_label="β",
            is_favorite=False,
        )
        toggled = sym.toggle_favorite()
        self.assertTrue(toggled.is_favorite)
        self.assertFalse(sym.is_favorite)  # Original unchanged


class TestSymbolCatalog(unittest.TestCase):
    def setUp(self):
        self.catalog = SymbolCatalog()

    def test_default_catalog_loaded(self):
        """Default catalog must contain standard mathematical symbols."""
        all_symbols = self.catalog.list_all()
        self.assertGreater(len(all_symbols), 20)

    def test_get_by_category(self):
        """get_by_category must return symbols belonging only to that category."""
        greek_symbols = self.catalog.get_by_category(SymbolCategory.GREEK)
        self.assertTrue(len(greek_symbols) > 0)
        for sym in greek_symbols:
            self.assertEqual(sym.category, SymbolCategory.GREEK)

    def test_get_favorites(self):
        """get_favorites must return only symbols marked as favorites."""
        favorites = self.catalog.get_favorites()
        self.assertTrue(len(favorites) > 0)
        for sym in favorites:
            self.assertTrue(sym.is_favorite)

    def test_search_symbols(self):
        """search_symbols must find matching symbols by name, description, or LaTeX."""
        results = self.catalog.search_symbols("integral")
        self.assertTrue(len(results) > 0)
        names = [s.name for s in results]
        self.assertIn("Integral", names)

    def test_toggle_favorite_in_catalog(self):
        """Toggling favorite status in catalog must update stored state."""
        all_symbols = self.catalog.list_all()
        target = all_symbols[0]
        initial_fav = target.is_favorite

        updated = self.catalog.toggle_favorite(target.id)
        self.assertIsNotNone(updated)
        self.assertNotEqual(updated.is_favorite, initial_fav)

        # Retrieve again to verify persistence in catalog instance
        retrieved = self.catalog.get_symbol(target.id)
        self.assertEqual(retrieved.is_favorite, updated.is_favorite)
