# SPDX-License-Identifier: GPL-3.0-only
"""Qt icons built from the drawings in ``icon_art.py``.

Icons are rendered once as pixmaps for each state (normal, hovered, checked), so a
button changes color without any extra code in the widget that shows it.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, QFileInfo, QSize, Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QFileIconProvider

from mathix.ui.resources.icon_art import app_icon_svg, icon_svg
from mathix.ui.themes.active import active_tokens

# Rendered large and scaled down by Qt, so the icon stays sharp on high-density screens.
_RENDER_SIZE = 96


def _pixmap_from_svg(svg: str, size: int = _RENDER_SIZE) -> QPixmap:
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    return QPixmap.fromImage(image)


def make_icon(name: str) -> QIcon:
    """Icon ``name`` that is muted at rest, bright when hovered and amber when checked."""
    tokens = active_tokens()
    icon = QIcon()
    rest = _pixmap_from_svg(icon_svg(name, tokens.text))
    bright = _pixmap_from_svg(icon_svg(name, tokens.text_strong))
    amber = _pixmap_from_svg(icon_svg(name, tokens.accent))
    muted = _pixmap_from_svg(icon_svg(name, tokens.text_muted))
    icon.addPixmap(rest, QIcon.Mode.Normal, QIcon.State.Off)
    icon.addPixmap(bright, QIcon.Mode.Active, QIcon.State.Off)
    icon.addPixmap(amber, QIcon.Mode.Normal, QIcon.State.On)
    icon.addPixmap(amber, QIcon.Mode.Active, QIcon.State.On)
    icon.addPixmap(muted, QIcon.Mode.Disabled, QIcon.State.Off)
    return icon


_APP_ICON_DIR = Path(__file__).parent / "icons"
_APP_ICON_SIZES = (32, 64, 128, 256, 512)


def app_icon() -> QIcon:
    """The window and launcher icon: the owner's artwork, in several sizes.

    If the image files are missing (a broken install) a simple drawn icon is used, so
    the window never ends up without one.
    """
    icon = QIcon()
    for size in _APP_ICON_SIZES:
        file = _APP_ICON_DIR / f"mathix-{size}.png"
        if file.is_file():
            icon.addFile(str(file), QSize(size, size))
    if icon.isNull():
        tokens = active_tokens()
        return QIcon(_pixmap_from_svg(app_icon_svg(tokens.accent, tokens.on_accent)))
    return icon


class ThemedFileIcons(QFileIconProvider):
    """Gives the file tree the same icons as the rest of the app, not the system's mix."""

    def __init__(self) -> None:
        super().__init__()
        tokens = active_tokens()
        self._folder = QIcon(_pixmap_from_svg(icon_svg("library", tokens.folder)))
        self._note = QIcon(_pixmap_from_svg(icon_svg("note", tokens.text_muted)))

    def icon(self, arg: QFileInfo | QFileIconProvider.IconType) -> QIcon:
        """Folder icon for folders and drives, note icon for everything else."""
        if isinstance(arg, QFileInfo):
            return self._folder if arg.isDir() else self._note
        if arg in (
            QFileIconProvider.IconType.Folder,
            QFileIconProvider.IconType.Drive,
        ):
            return self._folder
        return self._note
