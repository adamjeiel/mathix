# SPDX-License-Identifier: GPL-3.0-only
"""The small card that shows a formula as an image, just below the text cursor.

Decision and behavior: docs/decisions/0002-latex-rendering-engine.md and
docs/development/ui-spec.md (section 6). The card is a child of the editor's viewport,
not a separate window, so it never takes focus and is placed the same way on X11 and
Wayland.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QFontDatabase, QPixmap
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from mathix.math.rendering import FormulaRenderError, render
from mathix.ui.widgets.motion import soft_shadow

_MARGIN_X = 12
_MARGIN_Y = 8
_GAP = 6  # between the text line and the card
_EDGE = 6  # least distance to the edge of the editor
_BASE_DPI = 96


class FormulaPopup(QFrame):
    """Shows one formula; the controller decides when."""

    def __init__(self, host: QWidget) -> None:
        super().__init__(host)
        self.setObjectName("formulaPopup")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._host = host
        self._label = QLabel(self)
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(_MARGIN_X, _MARGIN_Y, _MARGIN_X, _MARGIN_Y)
        layout.addWidget(self._label)
        soft_shadow(self, blur=22, offset=3, alpha=80)
        self.hide()

    def show_formula(self, latex: str, anchor: QRect, *, color: str, font_size: float) -> None:
        """Draw ``latex`` and place the card under ``anchor`` (cursor line, host coordinates).

        When the formula cannot be drawn the raw text is shown instead, never an error.
        """
        scale = self.devicePixelRatioF()
        try:
            rendered = render(latex, font_size=font_size, color=color, dpi=round(_BASE_DPI * scale))
            pixmap = QPixmap()
            if not pixmap.loadFromData(rendered.png, "PNG"):
                raise FormulaRenderError("the image could not be read")
        except FormulaRenderError:
            self._show_raw(latex)
        else:
            pixmap.setDevicePixelRatio(scale)
            self._label.setFont(self.font())
            self._label.setPixmap(self._fit(pixmap))
        self.adjustSize()
        self.move(self._position_for(anchor))
        self.show()
        self.raise_()

    def _show_raw(self, latex: str) -> None:
        self._label.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self._label.setText(latex)

    def _fit(self, pixmap: QPixmap) -> QPixmap:
        """Shrink an image that would be wider than the editor."""
        room = self._host.width() - 2 * (_MARGIN_X + _EDGE)
        scale = pixmap.devicePixelRatio()
        if room > 0 and pixmap.width() / scale > room:
            return pixmap.scaledToWidth(
                round(room * scale), Qt.TransformationMode.SmoothTransformation
            )
        return pixmap

    def _position_for(self, anchor: QRect) -> QPoint:
        x = min(anchor.left(), self._host.width() - self.width() - _EDGE)
        x = max(_EDGE, x)
        below = anchor.bottom() + _GAP
        if below + self.height() <= self._host.height() - _EDGE:
            y = below
        else:  # no room under the line: put the card above it
            y = max(_EDGE, anchor.top() - _GAP - self.height())
        return QPoint(x, y)
