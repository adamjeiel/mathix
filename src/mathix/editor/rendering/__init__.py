# SPDX-License-Identifier: GPL-3.0-only
"""Native Qt rendering bridge for Markdown and mathematics.

This module provides a rendering interface and concrete native Qt renderer
for converting Markdown text and inline/block LaTeX expressions into styled
Qt presentation components. It avoids any web engine overhead by using pure
Qt Widgets, QTextDocument, and native painting primitives.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

try:
    from PySide6.QtGui import QColor, QFont, QTextDocument
    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False
    QTextDocument = object  # type: ignore


@dataclass(frozen=True, slots=True)
class RenderedChunk:
    """A segment of parsed content ready for display."""

    text: str
    is_heading: bool = False
    heading_level: int = 0
    is_math: bool = False
    is_math_block: bool = False
    is_bold: bool = False
    is_code: bool = False


class ContentRenderer(ABC):
    """Abstract rendering bridge interface."""

    @abstractmethod
    def render_markdown(self, markdown_text: str) -> QTextDocument:
        """Convert Markdown text to a formatted Qt QTextDocument."""

    @abstractmethod
    def render_math_preview(self, latex_text: str, is_block: bool = False) -> str:
        """Format a LaTeX string for basic text fallback rendering."""


class NativeQtRenderer(ContentRenderer):
    """Concrete renderer using native Qt formatting facilities."""

    def __init__(self, font_family: str = "Sans-Serif", base_font_size: int = 11) -> None:
        self._font_family = font_family
        self._base_font_size = base_font_size

    def render_markdown(self, markdown_text: str) -> QTextDocument:
        """Convert simple Markdown text to HTML-supported QTextDocument."""
        doc = QTextDocument()
        
        # Lightweight Markdown-to-HTML conversion supported natively by QTextDocument
        # Qt's QTextDocument natively understands a clean subset of HTML / Markdown
        doc.setMarkdown(markdown_text)
        
        default_font = QFont(self._font_family, self._base_font_size)
        doc.setDefaultFont(default_font)
        return doc

    def render_math_preview(self, latex_text: str, is_block: bool = False) -> str:
        """Return a formatted text representation for math fallback."""
        cleaned = latex_text.strip()
        if is_block:
            return f"\n  [ Math Block: {cleaned} ]\n"
        return f"[ {cleaned} ]"