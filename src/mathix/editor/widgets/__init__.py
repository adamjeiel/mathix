# SPDX-License-Identifier: GPL-3.0-only
"""Qt widgets for the Mathix note editor.

The pure-Python parts (EditorState) always import; the Qt widgets need PySide6.
"""

from __future__ import annotations

from mathix.editor.widgets.state import EditorState

try:
    from mathix.editor.widgets.highlighter import MarkdownHighlighter
    from mathix.editor.widgets.line_numbers import LineNumberArea
    from mathix.editor.widgets.markdown_editor import MarkdownEditor

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False

__all__ = [
    "PYSIDE_AVAILABLE",
    "EditorState",
    "LineNumberArea",
    "MarkdownEditor",
    "MarkdownHighlighter",
]
