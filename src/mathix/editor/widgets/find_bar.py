# SPDX-License-Identifier: GPL-3.0-only
"""A small search bar floating over the editor (Ctrl+F): find text inside the open note."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QToolButton, QWidget

from mathix.editor.palette import EditorPalette
from mathix.i18n import tr


class FindBar(QFrame):
    """Text box, match count and previous / next / close buttons."""

    query_changed = Signal(str)
    next_requested = Signal()
    previous_requested = Signal()
    closed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Create the text box, the match counter and the previous, next and close buttons."""
        super().__init__(parent)
        self.setObjectName("findBar")
        self._input = QLineEdit()
        self._input.setPlaceholderText(tr("find.placeholder"))
        self._input.setClearButtonEnabled(True)
        self._input.setMinimumWidth(180)
        self._count = QLabel("")
        buttons = []
        for text, tip, signal in (
            ("▲", tr("find.previous"), self.previous_requested),
            ("▼", tr("find.next"), self.next_requested),
            ("✕", tr("find.close"), None),
        ):
            button = QToolButton()
            button.setText(text)
            button.setToolTip(tip)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setAutoRaise(True)
            button.clicked.connect(signal.emit if signal is not None else self.close_bar)
            buttons.append(button)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(4)
        layout.addWidget(self._input)
        layout.addWidget(self._count)
        for button in buttons:
            layout.addWidget(button)
        self._input.textChanged.connect(self.query_changed)
        self._input.returnPressed.connect(self.next_requested)
        self.hide()

    def query(self) -> str:
        return str(self._input.text())

    def set_count(self, total: int, *, searching: bool) -> None:
        """Show how many matches there are (nothing while the box is empty)."""
        if not searching:
            self._count.setText("")
        elif total == 0:
            self._count.setText(tr("find.none"))
        else:
            self._count.setText(tr("find.count", count=total))

    def open_bar(self, preset: str = "") -> None:
        """Show the bar and focus the box; ``preset`` (the selection) fills it when given."""
        self.show()
        if preset:
            self._input.setText(preset)
        self._input.setFocus()
        self._input.selectAll()

    def close_bar(self) -> None:
        self.hide()
        self.closed.emit()

    def apply_colors(self, colors: EditorPalette) -> None:
        self.setStyleSheet(
            f"#findBar {{ background-color: {colors.gutter}; border: 1px solid {colors.grid};"
            " border-radius: 6px; }"
            f" #findBar QLabel {{ color: {colors.line_numbers}; }}"
            f" #findBar QToolButton {{ color: {colors.text}; }}"
            f" #findBar QLineEdit {{ background-color: {colors.background};"
            f" color: {colors.text}; border: 1px solid {colors.grid}; padding: 2px 4px; }}"
        )

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close_bar()
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and (
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        ):
            self.previous_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)
