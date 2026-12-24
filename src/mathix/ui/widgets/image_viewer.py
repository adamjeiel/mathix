# SPDX-License-Identifier: GPL-3.0-only
"""A window that shows an image of the library at full size, inside Mathix.

Opens fitted to the window. ``+`` / ``-`` or Ctrl + wheel zoom, ``0`` fits again, ``1`` shows the
real size, ``Esc`` closes. Several images can be viewed one after the other: the window is reused.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QImage, QImageReader, QKeyEvent, QPixmap, QResizeEvent, QWheelEvent
from PySide6.QtWidgets import QDialog, QLabel, QScrollArea, QVBoxLayout, QWidget

from mathix.i18n import tr
from mathix.ui.widgets.zoom_math import fit_zoom, step_zoom

_MAX_PIXELS = 120_000_000  # an image with more pixels than this is not opened


class ImageViewer(QDialog):
    """Shows one image file at a time; zoom and scroll."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the window with a scrollable picture and zoom shortcuts."""
        super().__init__(parent)
        self.resize(900, 650)
        self._image = QImage()
        self._name = ""
        self._zoom = 1.0
        self._fit = True

        self._picture = QLabel()
        self._picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._scroll = QScrollArea()
        self._scroll.setWidget(self._picture)
        self._scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._scroll.setWidgetResizable(False)
        self._scroll.viewport().installEventFilter(self)  # Ctrl + wheel zooms
        self._info = QLabel("")
        self._info.setObjectName("settingsHint")

        layout = QVBoxLayout(self)
        layout.addWidget(self._scroll, 1)
        layout.addWidget(self._info)

    def show_image(self, path: Path) -> bool:
        """Open ``path`` in the window. False (and nothing changes) if it cannot be read."""
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)  # respect the camera's rotation
        size = reader.size()
        if size.isValid() and size.width() * size.height() > _MAX_PIXELS:
            return False
        image = reader.read()
        if image.isNull():
            return False
        self._image, self._name = image, path.name
        self.setWindowTitle(path.name)
        self._fit = True
        self.show()
        self.raise_()
        self.activateWindow()
        self._render()
        return True

    def _render(self) -> None:
        """Redraw the picture at the current zoom, or fitted to the window."""
        if self._image.isNull():
            return
        view = self._scroll.viewport().size()
        if self._fit:
            self._zoom = fit_zoom(
                self._image.width(), self._image.height(), view.width(), view.height()
            )
        width = max(1, round(self._image.width() * self._zoom))
        height = max(1, round(self._image.height() * self._zoom))
        pixmap = QPixmap.fromImage(self._image)
        if (width, height) != (self._image.width(), self._image.height()):
            pixmap = pixmap.scaled(
                width,
                height,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        self._picture.setPixmap(pixmap)
        self._picture.resize(pixmap.size())
        self._info.setText(
            tr(
                "viewer.info",
                name=self._name,
                width=self._image.width(),
                height=self._image.height(),
                zoom=round(self._zoom * 100),
            )
        )

    def _zoom_by(self, steps: int) -> None:
        self._fit = False
        self._zoom = step_zoom(self._zoom, steps)
        self._render()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.text()
        if key in ("+", "="):
            self._zoom_by(1)
        elif key in ("-", "_"):
            self._zoom_by(-1)
        elif key == "0":
            self._fit = True
            self._render()
        elif key == "1":
            self._fit = False
            self._zoom = 1.0
            self._render()
        else:
            super().keyPressEvent(event)  # Esc closes the window

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (
            watched is self._scroll.viewport()
            and event.type() == QEvent.Type.Wheel
            and isinstance(event, QWheelEvent)
            and event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self._zoom_by(1 if event.angleDelta().y() > 0 else -1)
            return True
        return super().eventFilter(watched, event)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._fit:
            self._render()
