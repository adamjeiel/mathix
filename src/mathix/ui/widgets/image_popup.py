# SPDX-License-Identifier: GPL-3.0-only
"""The card that shows an image linked in the note, just below the cursor or the pointer.

It is the same card as the formula one (``FormulaPopup``): a child of the editor's viewport,
never taking focus. The image is read already reduced, so a large photo does not fill memory.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRect, QSize
from PySide6.QtGui import QImageReader, QPixmap

from mathix.i18n import tr
from mathix.ui.widgets.formula_popup import FormulaPopup

MAX_WIDTH = 480  # largest size shown, in device-independent pixels
MAX_HEIGHT = 320
_MAX_PIXELS = 120_000_000  # an image with more pixels than this is not opened


class ImagePopup(FormulaPopup):
    """Shows one image file; the controller decides when."""

    def show_image(self, path: Path, anchor: QRect) -> bool:
        """Show the image under ``anchor``. False if it cannot be read (nothing is shown)."""
        pixmap = self._load(path)
        if pixmap is None:
            return False
        self._label.setPixmap(self._fit(pixmap))
        self._place(anchor)
        return True

    def show_missing(self, target: str, anchor: QRect) -> None:
        """Say that the link points to nothing that can be shown (wrong path, too big...)."""
        self._label.setFont(self.font())
        message = tr("image.unavailable")
        self._label.setText(f"{message}\n{target}")
        self._place(anchor)

    def _place(self, anchor: QRect) -> None:
        self.adjustSize()
        self.move(self._position_for(anchor))
        self.show()
        self.raise_()

    def _load(self, path: Path) -> QPixmap | None:
        """Read an image scaled to fit the card; ``None`` if unreadable or too large."""
        ratio = self.devicePixelRatioF()
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)  # honor the camera's rotation
        size = reader.size()
        if size.isValid():
            if size.width() * size.height() > _MAX_PIXELS:
                return None
            factor = min(1.0, MAX_WIDTH * ratio / size.width(), MAX_HEIGHT * ratio / size.height())
            if factor < 1.0:
                reader.setScaledSize(
                    QSize(
                        max(1, round(size.width() * factor)), max(1, round(size.height() * factor))
                    )
                )
        image = reader.read()
        if image.isNull():
            return None
        pixmap = QPixmap.fromImage(image)
        pixmap.setDevicePixelRatio(ratio)
        return pixmap
