# SPDX-License-Identifier: GPL-3.0-only
"""Gruvbox theme definitions for Mathix UI.

Provides the universal Gruvbox color palette and stylesheet rules for Qt Widgets,
ensuring consistent styling across light and dark contexts as specified in ui-spec.md.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication

from mathix.ui.themes.active import (
    interface_family,
    serif_family,
    serif_preference,
    set_serif_family,
)
from mathix.ui.themes.fonts import load_serif_family
from mathix.ui.themes.stylesheet import build_stylesheet
from mathix.ui.themes.tokens import GRUVBOX_DARK_TOKENS, Tokens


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


def apply_app_font(app: QApplication) -> None:
    """Set the application font (Helvetica 11 pt) and find the serif for titles.

    Done once at start-up, after the ``QApplication`` exists.
    """
    app.setFont(QFont(interface_family(), 11))
    set_serif_family(load_serif_family(serif_preference()))


def apply_theme_colors(app: QApplication, tokens: Tokens) -> None:
    """Paint the whole application with ``tokens`` (palette and style sheet).

    Safe to call again at any time: windows that are open change colors on the spot, and
    the font is left alone.
    """
    t = tokens
    palette = QPalette()
    for role, color in (
        (QPalette.ColorRole.Window, t.canvas),
        (QPalette.ColorRole.WindowText, t.text),
        (QPalette.ColorRole.Base, t.canvas),
        (QPalette.ColorRole.AlternateBase, t.panel),
        (QPalette.ColorRole.Text, t.text),
        (QPalette.ColorRole.Button, t.raised),
        (QPalette.ColorRole.ButtonText, t.text),
        (QPalette.ColorRole.Highlight, t.accent),
        (QPalette.ColorRole.HighlightedText, t.on_accent),
        (QPalette.ColorRole.PlaceholderText, t.text_muted),
        (QPalette.ColorRole.ToolTipBase, t.chrome),
        (QPalette.ColorRole.ToolTipText, t.text),
        (QPalette.ColorRole.Link, t.accent),
    ):
        palette.setColor(role, QColor(color))
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(t.text_muted))

    app.setPalette(palette)
    # Rules for every widget kind (buttons, inputs, scroll bars...) come from the tokens.
    app.setStyleSheet(build_stylesheet(t, serif_family(), interface_family()))


def apply_gruvbox_theme(app: QApplication) -> None:
    """Apply the dark Gruvbox theme and the Helvetica font (kept for simple callers)."""
    apply_app_font(app)
    apply_theme_colors(app, GRUVBOX_DARK_TOKENS)
