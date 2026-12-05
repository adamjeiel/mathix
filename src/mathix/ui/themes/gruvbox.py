# SPDX-License-Identifier: GPL-3.0-only
"""Gruvbox theme definitions for Mathix UI.

Provides the universal Gruvbox color palette and stylesheet rules for Qt Widgets,
ensuring consistent styling across light and dark contexts as specified in ui-spec.md.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication


class GruvboxPalette:
    """Universal Gruvbox color definitions."""

    # Project colors chosen by the owner: the app "black" and the accent.
    BLACK = "#3c3836"
    ACCENT = "#ebdbb2"
    RAISED = "#504945"  # buttons and panels that must stand out from BLACK
    RAISED_HOVER = "#665c54"

    # Dark background tones
    BG0_HARD = "#1d2021"
    BG0 = "#282828"
    BG1 = "#3c3836"
    BG2 = "#504945"

    # Light foreground tones
    FG0 = "#fbf1c7"
    FG1 = "#ebdbb2"
    FG2 = "#d5c4a1"

    # Accent colors
    RED = "#cc241d"
    GREEN = "#98971a"
    YELLOW = "#d79921"
    BLUE = "#458588"
    PURPLE = "#b16286"
    AQUA = "#689d6a"
    GRAY = "#928374"
    ORANGE = "#d65d0e"


def apply_gruvbox_theme(app: QApplication) -> None:
    """Apply the universal Gruvbox theme and Helvetica font to the QApplication.

    Args:
        app: The active QApplication instance.
    """
    # Set global application font to Helvetica
    font = QFont("Helvetica", 11)
    app.setFont(font)

    # Set up Qt Palette for Gruvbox
    palette = QPalette()
    p = GruvboxPalette

    palette.setColor(QPalette.ColorRole.Window, QColor(p.BLACK))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(p.ACCENT))
    palette.setColor(QPalette.ColorRole.Base, QColor(p.BLACK))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(p.RAISED))
    palette.setColor(QPalette.ColorRole.Text, QColor(p.ACCENT))
    palette.setColor(QPalette.ColorRole.Button, QColor(p.RAISED))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(p.ACCENT))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(p.ACCENT))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(p.BLACK))

    app.setPalette(palette)

    # Global stylesheet for specific widget adjustments
    stylesheet = f"""
        QMainWindow, QWidget {{
            background-color: {p.BLACK};
            color: {p.ACCENT};
            font-family: 'Helvetica';
        }}
        QMenuBar, QToolBar, QStatusBar {{
            background-color: {p.RAISED};
            color: {p.ACCENT};
        }}
        QPushButton {{
            background-color: {p.RAISED};
            border: 1px solid {p.RAISED_HOVER};
            padding: 5px 10px;
            border-radius: 4px;
        }}
        QPushButton:hover {{
            background-color: {p.RAISED_HOVER};
        }}
        QTreeView {{
            selection-background-color: {p.ACCENT};
            selection-color: {p.BLACK};
        }}
    """
    # The editor colors itself (see editor/palette.py), so no QPlainTextEdit rule here.
    app.setStyleSheet(stylesheet)
