# SPDX-License-Identifier: GPL-3.0-only
"""Mathix's own push button: drawn with the theme colors, with soft hover and press feedback.

Compared with the plain Qt button it fades smoothly between its resting and hover colors,
presses in slightly when clicked, shows a clear focus ring and never looks different between
desktops. Variants: ``secondary`` (default), ``primary`` (the main action; a default dialog
button also looks primary), ``ghost`` (no frame until hovered) and ``tile`` (a square symbol
button). Colors are read when painting, so a theme change needs no extra work.
"""

from __future__ import annotations

from typing import Literal

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QEnterEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QPushButton, QWidget

from mathix.ui.themes.active import active_tokens
from mathix.ui.widgets.motion import FAST_MS, motion_enabled

Variant = Literal["secondary", "primary", "ghost", "tile"]
_MIN_HEIGHT = 32
_PAD_X = 16


def _mix(first: str, second: str, amount: float) -> QColor:
    """The color ``amount`` (0..1) of the way from ``first`` to ``second``."""
    a, b = QColor(first), QColor(second)
    return QColor(
        round(a.red() + (b.red() - a.red()) * amount),
        round(a.green() + (b.green() - a.green()) * amount),
        round(a.blue() + (b.blue() - a.blue()) * amount),
        round(a.alpha() + (b.alpha() - a.alpha()) * amount),
    )


class Button(QPushButton):
    """A themed push button with animated hover and press feedback."""

    def __init__(
        self, text: str = "", parent: QWidget | None = None, *, variant: Variant = "secondary"
    ) -> None:
        super().__init__(text, parent)
        self._variant: Variant = variant
        self._hover = 0.0
        self._fade = QVariantAnimation(self)
        self._fade.setDuration(FAST_MS)
        self._fade.valueChanged.connect(self._set_hover)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    # -- public ---------------------------------------------------------------

    def variant(self) -> Variant:
        return self._variant

    def set_variant(self, variant: Variant) -> None:
        self._variant = variant
        self.update()

    def hover_progress(self) -> float:
        """0 at rest, 1 fully hovered (it moves smoothly between the two)."""
        return self._hover

    # -- feedback -------------------------------------------------------------

    def _set_hover(self, value: object) -> None:
        self._hover = float(value)  # type: ignore[arg-type]
        self.update()

    def _glide_to(self, target: float) -> None:
        self._fade.stop()
        if not motion_enabled():
            self._set_hover(target)
            return
        self._fade.setStartValue(self._hover)
        self._fade.setEndValue(target)
        self._fade.start()

    def enterEvent(self, event: QEnterEvent) -> None:
        self._glide_to(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self._glide_to(0.0)
        super().leaveEvent(event)

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.EnabledChange and not self.isEnabled():
            self._fade.stop()
            self._hover = 0.0
        super().changeEvent(event)

    # -- size -----------------------------------------------------------------

    def sizeHint(self) -> QSize:
        if self._variant == "tile":
            return QSize(40, 40)
        metrics = self.fontMetrics()
        width = metrics.horizontalAdvance(self.text()) + 2 * _PAD_X
        return QSize(max(width, 72), max(_MIN_HEIGHT, metrics.height() + 14))

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    # -- painting -------------------------------------------------------------

    def _colors(self) -> tuple[QColor, QColor, QColor]:
        """(background, border, text) for the current state."""
        t = active_tokens()
        hover = self._hover
        if not self.isEnabled():
            return QColor(t.panel), QColor(t.border), QColor(t.text_muted)
        if self._variant == "primary" or (self._variant != "tile" and self.isDefault()):
            background = _mix(t.accent, t.text_strong, hover)
            return background, background, QColor(t.on_accent)
        if self._variant == "ghost":
            background = QColor(t.raised)
            background.setAlpha(round(255 * hover))
            return background, QColor(0, 0, 0, 0), QColor(t.text)
        if self._variant == "tile":
            return (
                _mix(t.panel, t.raised, hover),
                _mix(t.border, t.accent, hover),
                QColor(t.text_strong if hover > 0.5 else t.text),
            )
        return _mix(t.raised, t.raised_hover, hover), QColor(t.border), QColor(t.text)

    def paintEvent(self, _event: QPaintEvent) -> None:
        """Draw the button with its current colors, pressed state and focus ring."""
        t = active_tokens()
        background, border, text = self._colors()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.isDown():  # pressed: a tiny inset, like a physical key
            rect = rect.adjusted(1.0, 1.0, -1.0, -1.0)
            background = background.darker(108)
        painter.setPen(QPen(border, 1))
        painter.setBrush(background)
        radius = t.radius if self._variant == "tile" else t.radius_small
        painter.drawRoundedRect(rect, radius, radius)
        if self.hasFocus() and self.isEnabled():
            ring = QColor(t.accent)
            ring.setAlpha(200)
            painter.setPen(QPen(ring, 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect.adjusted(1.5, 1.5, -1.5, -1.5), radius, radius)
        font = painter.font()
        font.setBold(self._variant == "primary" or self.isDefault())
        painter.setFont(font)
        painter.setPen(text)
        label = self.fontMetrics().elidedText(
            self.text(), Qt.TextElideMode.ElideRight, int(rect.width()) - 2 * 8
        )
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)
