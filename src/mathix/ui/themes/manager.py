# SPDX-License-Identifier: GPL-3.0-only
"""Switches the whole application between the dark and light themes while it runs.

The user picks "system", "dark" or "light" in Settings. With "system" the theme follows
the desktop and changes by itself when the desktop changes. Every switch repaints the
application and then emits ``changed`` so windows can redraw what Qt does not restyle by
itself (icons, the editor colors, the save badge).
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QApplication

from mathix.ui.themes.active import set_active_theme
from mathix.ui.themes.gruvbox import apply_theme_colors
from mathix.ui.themes.resolve import SYSTEM, resolve_theme
from mathix.ui.themes.tokens import tokens_for


class ThemeManager(QObject):
    """Holds the chosen theme and applies it to the application."""

    changed = Signal(str)  # the resolved theme: "dark" or "light"

    def __init__(self, app: QApplication, setting: str = SYSTEM) -> None:
        super().__init__(app)
        self._app = app
        self._setting = setting
        self._name: str | None = None
        hints = app.styleHints()
        if hasattr(hints, "colorSchemeChanged"):  # Qt 6.5 and newer
            hints.colorSchemeChanged.connect(self._on_system_changed)

    @property
    def name(self) -> str:
        """The theme on screen, ``"dark"`` or ``"light"`` (resolved)."""
        return self._name or self._resolve()

    @property
    def setting(self) -> str:
        """What the user chose: ``"system"``, ``"dark"`` or ``"light"``."""
        return self._setting

    def system_is_dark(self) -> bool | None:
        """What the desktop prefers; ``None`` when it does not say."""
        try:
            scheme = self._app.styleHints().colorScheme()
        except AttributeError:  # Qt older than 6.5
            return None
        if scheme == Qt.ColorScheme.Dark:
            return True
        if scheme == Qt.ColorScheme.Light:
            return False
        return None

    def start(self) -> None:
        """Paint the application for the first time (before the first window is shown)."""
        self._apply()

    def set_setting(self, setting: str) -> None:
        """The user changed the choice; switch now if the result is a different theme."""
        self._setting = setting
        self._apply()

    def _resolve(self) -> str:
        return resolve_theme(self._setting, self.system_is_dark())

    def _on_system_changed(self, *_args: object) -> None:
        if self._setting == SYSTEM:  # an explicit dark or light choice ignores the desktop
            self._apply()

    def _apply(self) -> None:
        name = self._resolve()
        if name == self._name:
            return
        first = self._name is None
        self._name = name
        set_active_theme(name)
        apply_theme_colors(self._app, tokens_for(name))
        if not first:  # at start-up there is nothing to redraw yet
            self.changed.emit(name)
