# SPDX-License-Identifier: GPL-3.0-only
"""The color list of the Settings window: one swatch per interface color, grouped by role.

Colors are split into primary (surfaces and text), secondary (buttons, lines, titles) and
accent (highlights and status). Clicking a swatch opens a color picker; every row has its own
Reset button. The widget only reports what the user picked; the Settings window decides how
to preview and save it.
"""

from __future__ import annotations

import re

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from mathix.i18n import tr
from mathix.ui.themes.appearance import TOKEN_GROUPS
from mathix.ui.themes.tokens import GRUVBOX_DARK_TOKENS, Tokens
from mathix.ui.widgets.buttons import Button

# Colors the style sheet accepts with a transparency, written as rgba(r, g, b, alpha).
ALPHA_FIELDS = frozenset({"accent_soft", "select_bg"})

# (label, tooltip) texts of each color, and the title of each group.
_TEXTS = {
    "canvas": ("settings.color_canvas", "settings.color_canvas_tip"),
    "chrome": ("settings.color_chrome", "settings.color_chrome_tip"),
    "panel": ("settings.color_panel", "settings.color_panel_tip"),
    "text": ("settings.color_text", "settings.color_text_tip"),
    "raised": ("settings.color_raised", "settings.color_raised_tip"),
    "border": ("settings.color_border", "settings.color_border_tip"),
    "text_muted": ("settings.color_text_muted", "settings.color_text_muted_tip"),
    "title": ("settings.color_title", "settings.color_title_tip"),
    "folder": ("settings.color_folder", "settings.color_folder_tip"),
    "accent": ("settings.color_accent", "settings.color_accent_tip"),
    "on_accent": ("settings.color_on_accent", "settings.color_on_accent_tip"),
    "select_bg": ("settings.color_select_bg", "settings.color_select_bg_tip"),
    "select_fg": ("settings.color_select_fg", "settings.color_select_fg_tip"),
    "success": ("settings.color_success", "settings.color_success_tip"),
    "danger": ("settings.color_danger", "settings.color_danger_tip"),
}
_GROUP_TITLES = {
    "primary": "settings.color_group_primary",
    "secondary": "settings.color_group_secondary",
    "accent": "settings.color_group_accent",
}
_RGBA = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)")


def to_qcolor(value: str) -> QColor:
    """The color a file value stands for (``#rrggbb`` or ``rgba(r, g, b, a)``)."""
    match = _RGBA.fullmatch(value.strip())
    if match:
        red, green, blue, alpha = match.groups()
        return QColor(int(red), int(green), int(blue), round(float(alpha or 1) * 255))
    return QColor(value)


def color_text(color: QColor, *, allow_alpha: bool) -> str:
    """The file value for ``color``: ``#rrggbb``, or ``rgba(...)`` when it is see-through."""
    if allow_alpha and color.alpha() < 255:
        alpha = f"{round(color.alpha() / 255, 2):g}"
        return f"rgba({color.red()}, {color.green()}, {color.blue()}, {alpha})"
    return color.name()


class ColorEditor(QWidget):
    """Swatches for the interface colors of one theme, with a reset button on each."""

    color_edited = Signal(str, str)  # token name, new value
    reset_all_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Create one swatch and one reset button for each editable color."""
        super().__init__(parent)
        self._swatches: dict[str, QPushButton] = {}
        self._resets: dict[str, Button] = {}
        self._values: dict[str, str] = {}
        self._base = GRUVBOX_DARK_TOKENS  # what Reset goes back to; set by show_colors

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        header = QHBoxLayout()
        self._heading = QLabel()
        self._heading.setObjectName("settingsHint")
        self.reset_all_button = Button(tr("settings.colors_reset_all"))
        self.reset_all_button.setToolTip(tr("settings.colors_reset_all_tip"))
        self.reset_all_button.clicked.connect(self.reset_all_requested)
        header.addWidget(self._heading, stretch=1)
        header.addWidget(self.reset_all_button)
        layout.addLayout(header)

        for group, fields in TOKEN_GROUPS:
            title = QLabel(tr(_GROUP_TITLES[group]))
            title.setObjectName("settingsGroup")
            layout.addWidget(title)
            grid = QGridLayout()
            grid.setHorizontalSpacing(10)
            grid.setVerticalSpacing(6)
            grid.setColumnStretch(1, 1)
            for row, name in enumerate(fields):
                label_key, tip_key = _TEXTS[name]
                label = QLabel(tr(label_key))
                label.setToolTip(tr(tip_key))
                swatch = QPushButton()
                swatch.setObjectName("colorSwatch")
                swatch.setToolTip(tr(tip_key))
                swatch.clicked.connect(lambda _checked=False, n=name: self._pick(n))
                reset = Button(tr("settings.color_reset"), variant="ghost")
                reset.setToolTip(tr("settings.color_reset_tip"))
                reset.clicked.connect(lambda _checked=False, n=name: self.reset_color(n))
                grid.addWidget(label, row, 0)
                grid.addWidget(swatch, row, 1)
                grid.addWidget(reset, row, 2)
                self._swatches[name] = swatch
                self._resets[name] = reset
            layout.addLayout(grid)

    # -----------------------------------------------------------------------

    def show_colors(self, theme_label: str, current: Tokens, base: Tokens) -> None:
        """Show ``current`` colors; ``base`` is what each Reset button goes back to."""
        self._heading.setText(tr("settings.colors_editing", theme=theme_label))
        self._base = base
        changed = False
        for name, swatch in self._swatches.items():
            value = str(getattr(current, name))
            self._values[name] = value
            swatch.setText(value)
            swatch.setStyleSheet(self._swatch_style(value))
            differs = value != str(getattr(base, name))
            self._resets[name].setEnabled(differs)
            changed = changed or differs
        self.reset_all_button.setEnabled(changed)

    @staticmethod
    def _swatch_style(value: str) -> str:
        color = to_qcolor(value)
        # Text over a see-through color is judged against white, the usual page behind it.
        shown = QColor(255, 255, 255) if color.alpha() < 128 else color
        ink = "#000000" if shown.lightness() > 140 else "#ffffff"
        return (
            f"QPushButton#colorSwatch {{ background-color: {value}; color: {ink};"
            " border: 1px solid #808080; padding: 4px 10px; text-align: left; }"
        )

    def color_of(self, name: str) -> str:
        """The value a swatch currently shows."""
        return self._values[name]

    def set_color(self, name: str, value: str) -> None:
        """Report that the user chose ``value`` for ``name`` (the window then repaints us)."""
        if value != self._values.get(name):
            self.color_edited.emit(name, value)

    def reset_color(self, name: str) -> None:
        """Go back to the scheme's own color for ``name``."""
        self.set_color(name, str(getattr(self._base, name)))

    def _pick(self, name: str) -> None:
        options = (
            QColorDialog.ColorDialogOption.ShowAlphaChannel
            if name in ALPHA_FIELDS
            else QColorDialog.ColorDialogOption(0)
        )
        color = QColorDialog.getColor(
            to_qcolor(self._values[name]), self, tr("settings.color_pick_title"), options
        )
        if color.isValid():
            self.set_color(name, color_text(color, allow_alpha=name in ALPHA_FIELDS))
