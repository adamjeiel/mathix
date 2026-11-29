# SPDX-License-Identifier: GPL-3.0-only
"""Gruvbox theme definitions for Mathix UI.

Provides the universal Gruvbox color palette and stylesheet rules for Qt Widgets,
ensuring consistent styling across light and dark contexts as specified in ui-spec.md.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette


class GruvboxPalette:
    """Universal Gruvbox color definitions."""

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


def apply_gruvbox_theme(app) -> None:
    """Apply the universal Gruvbox theme and Helvetica font to the QApplication.

    Args:
        app: The active QApplication instance.
    """
    from PySide6.QtGui import QFont

    # Set global application font to Helvetica
    font = QFont("Helvetica", 11)
    app.setFont(font)

    # Set up Qt Palette for Gruvbox
    palette = QPalette()
    p = GruvboxPalette

    palette.setColor(QPalette.ColorRole.Window, QColor(p.BG0))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(p.FG1))
    palette.setColor(QPalette.ColorRole.Base, QColor(p.BG0_HARD))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(p.BG1))
    palette.setColor(QPalette.ColorRole.Text, QColor(p.FG1))
    palette.setColor(QPalette.ColorRole.Button, QColor(p.BG1))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(p.FG1))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(p.YELLOW))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(p.BG0))

    app.setPalette(palette)

    # Global stylesheet for specific widget adjustments
    stylesheet = f"""
        QMainWindow, QWidget {{
            background-color: {p.BG0};
            color: {p.FG1};
            font-family: 'Helvetica';
        }}
        QMenuBar, QToolBar, QStatusBar {{
            background-color: {p.BG1};
            color: {p.FG1};
        }}
        QPushButton {{
            background-color: {p.BG1};
            border: 1px solid {p.BG2};
            padding: 5px 10px;
            border-radius: 4px;
        }}
        QPushButton:hover {{
            background-color: {p.BG2};
        }}
        QPlainTextEdit {{
            background-color: {p.BG0_HARD};
            color: {p.FG0};
            selection-background-color: {p.BLUE};
        }}
    """
    app.setStyleSheet(stylesheet)
