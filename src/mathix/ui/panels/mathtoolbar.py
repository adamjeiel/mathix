# SPDX-License-Identifier: GPL-3.0-only
"""Math toolbar panel for Mathix UI.

Displays favorite mathematical symbols from the SymbolCatalog in a docked right-side
panel, emitting LaTeX snippets when clicked to insert them into the active editor.
"""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from mathix.i18n import tr, tr_symbol
from mathix.math.symbols import MathSymbol, SymbolCatalog
from mathix.ui.widgets.buttons import Button


class MathToolbarPanel(QWidget):
    """Docked right-side math symbol toolbar panel.

    Signals:
        symbol_clicked: Emitted with the LaTeX snippet when a symbol button is clicked.
    """

    symbol_clicked = Signal(str)
    # The whole symbol (snippet and where the cursor goes), for the editor to insert.
    symbol_chosen = Signal(object)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        catalog: SymbolCatalog | None = None,
    ) -> None:
        """Build one button for each symbol of the catalog."""
        super().__init__(parent)

        self._catalog = catalog or SymbolCatalog()
        self._buttons: list[QPushButton] = []

        # Styled by the application style sheet through these names.
        self.setObjectName("mathPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)

        title = QLabel(tr("toolbar.title"), self)
        title.setObjectName("panelTitle")
        layout.addWidget(title)

        # Grid for quick-access favorite symbols
        self._grid_layout = QGridLayout()
        self._grid_layout.setSpacing(6)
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
            btn = Button(sym.display_label, self, variant="tile")
            btn.setToolTip(f"{tr_symbol(sym.name)} ({sym.latex_snippet})")
            btn.setObjectName("symbolButton")
            btn.setFixedSize(40, 40)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            # Capture latex snippet in closure
            btn.clicked.connect(lambda checked=False, s=sym: self._on_symbol_button(s))

            self._grid_layout.addWidget(btn, row, col)
            self._buttons.append(btn)

            col += 1
            if col >= max_cols:
                col = 0
                row += 1

    def _on_symbol_button(self, symbol: MathSymbol) -> None:
        self.symbol_clicked.emit(symbol.latex_snippet)
        self.symbol_chosen.emit(symbol)

    def get_favorite_buttons(self) -> Sequence[QPushButton]:
        """Return the list of rendered favorite symbol buttons."""
        return self._buttons
