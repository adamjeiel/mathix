# SPDX-License-Identifier: GPL-3.0-only
"""Switches the whole application between the dark and light themes while it runs.

The user picks "system", "dark" or "light" in Settings. With "system" the theme follows
the desktop and changes by itself when the desktop changes. Every switch repaints the
application and then emits ``changed`` so windows can redraw what Qt does not restyle by
itself (icons, the editor colors, the save badge).
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QObject, Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from mathix.ui.themes.active import (
    interface_family,
    serif_preference,
    set_active_theme,
    set_serif_family,
)
from mathix.ui.themes.appearance import (
    Appearance,
    appearance_path,
    apply_appearance,
    load_appearance,
)
from mathix.ui.themes.fonts import current_serif_family
from mathix.ui.themes.gruvbox import apply_theme_colors
from mathix.ui.themes.resolve import SYSTEM, resolve_theme
from mathix.ui.themes.tokens import tokens_for


class ThemeManager(QObject):
    """Holds the chosen theme and applies it to the application."""

    changed = Signal(str)  # the resolved theme: "dark" or "light"
    appearance_problems = Signal(list)  # warnings about the appearance file (list of str)

    def __init__(self, app: QApplication, setting: str = SYSTEM) -> None:
        super().__init__(app)
        self._app = app
        self._setting = setting
        self._name: str | None = None
        self._watcher: QFileSystemWatcher | None = None
        self._file_stamp: tuple[int, int] | None = None
        self._reload_timer = QTimer(self)
        self._reload_timer.setSingleShot(True)
        self._reload_timer.setInterval(400)  # editors save in several steps; wait for the end
        self._reload_timer.timeout.connect(self._reload_if_file_changed)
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

    def watch_appearance_file(self) -> None:
        """Reload the look by itself whenever the appearance file is saved."""
        path = appearance_path()
        self._file_stamp = self._stamp(path)
        self._watcher = QFileSystemWatcher(self)
        for watched in (path.parent, path):
            if watched.exists():
                self._watcher.addPath(str(watched))
        self._watcher.fileChanged.connect(self._schedule_reload)
        self._watcher.directoryChanged.connect(self._schedule_reload)

    @staticmethod
    def _stamp(path: Path) -> tuple[int, int] | None:
        try:
            info = path.stat()
        except OSError:
            return None
        return (info.st_mtime_ns, info.st_size)

    def _schedule_reload(self, *_args: object) -> None:
        self._reload_timer.start()

    def _reload_if_file_changed(self) -> None:
        path = appearance_path()
        watcher = self._watcher
        if watcher is not None and path.exists() and str(path) not in watcher.files():
            watcher.addPath(str(path))  # an editor that replaces the file drops the watch
        stamp = self._stamp(path)
        if stamp != self._file_stamp:  # the folder also holds other files that change
            self._file_stamp = stamp
            self.reload_appearance()

    def reload_appearance(self) -> list[str]:
        """Read the appearance file again and repaint everything; return its warnings."""
        appearance = load_appearance()
        self._show(appearance)
        if appearance.warnings:
            self.appearance_problems.emit(list(appearance.warnings))
        return list(appearance.warnings)

    def preview_appearance(self, appearance: Appearance | None) -> None:
        """Show ``appearance`` on screen without saving it; ``None`` goes back to the file.

        The Settings window uses this so a color scheme or a color can be judged on the real
        window before OK. Nothing is written and no warning box is shown.
        """
        self._show(load_appearance() if appearance is None else appearance)

    def _show(self, appearance: Appearance) -> None:
        apply_appearance(appearance)
        set_serif_family(current_serif_family(serif_preference()))
        font = QFont(self._app.font())
        font.setFamily(interface_family())
        self._app.setFont(font)
        self._apply(force=True)

    def _resolve(self) -> str:
        return resolve_theme(self._setting, self.system_is_dark())

    def _on_system_changed(self, *_args: object) -> None:
        if self._setting == SYSTEM:  # an explicit dark or light choice ignores the desktop
            self._apply()

    def _apply(self, *, force: bool = False) -> None:
        name = self._resolve()
        if name == self._name and not force:
            return
        first = self._name is None
        self._name = name
        set_active_theme(name)
        apply_theme_colors(self._app, tokens_for(name))
        if not first:  # at start-up there is nothing to redraw yet
            self.changed.emit(name)
