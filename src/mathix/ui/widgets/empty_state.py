# SPDX-License-Identifier: GPL-3.0-only
"""Calm "nothing here yet" cards: a title, one line of help and an optional action.

``EmptyState`` is the card itself. ``EmptyStateOverlay`` places one in the middle of another
widget (the writing area) and fades in, so the person always knows what to do next instead of
staring at a blank page.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from mathix.ui.widgets.buttons import Button
from mathix.ui.widgets.motion import fade_in, soft_shadow

CARD_WIDTH = 360


class EmptyState(QWidget):
    """A title, a hint and (optionally) one primary button, on a rounded card."""

    action_clicked = Signal()

    def __init__(
        self,
        title: str,
        hint: str,
        action_text: str | None = None,
        parent: QWidget | None = None,
        *,
        elevated: bool = False,
    ) -> None:
        """Build the card with a title, a hint and an optional button."""
        super().__init__(parent)
        self.setObjectName("emptyState")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(8)
        self._title = QLabel(title)
        self._title.setObjectName("emptyTitle")
        self._hint = QLabel(hint)
        self._hint.setObjectName("emptyHint")
        for label in (self._title, self._hint):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            layout.addWidget(label)
        self.action = Button(action_text or "", variant="primary")
        self.action.clicked.connect(self.action_clicked)
        layout.addSpacing(8)
        layout.addWidget(self.action, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.action.setVisible(bool(action_text))
        if elevated:
            soft_shadow(self)

    def set_texts(self, title: str, hint: str, action_text: str | None = None) -> None:
        """Change what the card says; no ``action_text`` hides the button."""
        self._title.setText(title)
        self._hint.setText(hint)
        self.action.setText(action_text or "")
        self.action.setVisible(bool(action_text))

    def texts(self) -> tuple[str, str]:
        """(title, hint) as shown."""
        return self._title.text(), self._hint.text()


class EmptyStateOverlay(QWidget):
    """An ``EmptyState`` card centered over ``host`` (it follows the host's size)."""

    def __init__(self, host: QWidget) -> None:
        super().__init__(host)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.card = EmptyState("", "", None, self, elevated=True)
        self.card.setFixedWidth(CARD_WIDTH)
        self._host = host
        host.installEventFilter(self)
        self._fit()
        self.hide()

    def show_with(self, title: str, hint: str, action_text: str | None) -> None:
        """Say ``title`` / ``hint`` (and offer ``action_text``), fading in if it was hidden."""
        self.card.set_texts(title, hint, action_text)
        self.card.adjustSize()
        was_hidden = self.isHidden()
        self._fit()
        self.show()
        self.raise_()
        if was_hidden:
            fade_in(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._host and event.type() == QEvent.Type.Resize:
            self._fit()
        return False

    def _fit(self) -> None:
        self.setGeometry(self._host.rect())
        self.card.adjustSize()
        size = self.card.size()
        self.card.move((self.width() - size.width()) // 2, (self.height() - size.height()) // 2)
