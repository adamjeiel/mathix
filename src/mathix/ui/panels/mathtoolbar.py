# SPDX-License-Identifier: GPL-3.0-only
"""Math toolbar panel for Mathix UI.

Displays favorite mathematical symbols from the SymbolCatalog in a docked right-side
panel, emitting LaTeX snippets when clicked to insert them into the active editor.
"""

from __future__ import annotations

from typing import Optional, Sequence

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QPushButton, QVBoxLayout, QWidget, QLabel

from mathix.math.symbols import MathSymbol, SymbolCatalog


class MathToolbarPanel(QWidget):
    """Docked right-side math symbol toolbar panel.

    Signals:
        symbol_clicked: Emitted with the LaTeX snippet when a symbol button is clicked.
    """

    symbol_clicked = Signal(str)

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        *,
        catalog: Optional[SymbolCatalog] = None,
    ) -> None:
        super().__init__(parent)

        self._catalog = catalog or SymbolCatalog()
        self._buttons: list[QPushButton] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        title = QLabel("Math Symbols", self)
        layout.addWidget(title)

        # Grid for quick-access favorite symbols
        self._grid_layout = QGridLayout()
        layout.addLayout(self._grid_layout)
        layout.addStretch()

        self.setLayout(layout)
        self.refresh_favorites()

    def refresh_favorites(self) -> None:
        """Rebuild favorite symbol buttons from the catalog."""
        # Clear existing buttons
        for btn in self._buttons:
            btn.setParent(None)
            btn.deleteLater()
        self._buttons.clear()

        favorites = self._catalog.get_favorites()
        row, col = 0, 0
        max_cols = 3

        for sym in favorites:
            btn = QPushButton(sym.display_label, self)
            btn.setToolTip(f"{sym.name} ({sym.latex_snippet})")
            btn.setFixedSize(40, 40)
            # Capture latex snippet in closure
            snippet = sym.latex_snippet
            btn.clicked.connect(lambda checked=False, s=snippet: self.symbol_clicked.emit(s))
            
            self._grid_layout.addWidget(btn, row, col)
            self._buttons.append(btn)

            col += 1
            if col >= max_cols:
                col = 0
                row += 1

    def get_favorite_buttons(self) -> Sequence[QPushButton]:
        """Return the list of rendered favorite symbol buttons."""
        return self._buttons
