# SPDX-License-Identifier: GPL-3.0-only
"""LaTeX snippet insertion logic for Mathix.

This module formats mathematical snippets and computes exact cursor offsets
and selection wraps when inserting LaTeX symbols into the active editor. It
allows seamless insertion of inline math ($...$), block math ($$...$$), or raw
snippets with automatic cursor placement inside templates (e.g. inside `\\frac{}{}`).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from mathix.math.symbols.catalog import MathSymbol


class MathWrapMode(Enum):
    """Wrapping modes for inserted math snippets."""

    RAW = "raw"        # Insert LaTeX snippet as-is without surrounding delimiters
    INLINE = "inline"  # Wrap snippet in inline delimiters ($...$)
    BLOCK = "block"    # Wrap snippet in block delimiters ($$\n...\n$$)


@dataclass(frozen=True, slots=True)
class InsertionResult:
    """Calculated result of a snippet insertion operation.

    Attributes:
        text_to_insert: Formatted text string to place at cursor / replace selection.
        cursor_offset_from_end: Relative cursor movement from the end of inserted
            text. Negative value moves cursor left into template slots (e.g. -1).
        was_selection_wrapped: True if pre-existing selected text was wrapped.
    """

    text_to_insert: str
    cursor_offset_from_end: int
    was_selection_wrapped: bool = False


def format_math_snippet(
    latex_snippet: str,
    wrap_mode: MathWrapMode = MathWrapMode.RAW,
    selected_text: str = "",
) -> str:
    """Format a LaTeX snippet based on wrap mode and active selection.

    Args:
        latex_snippet: Base LaTeX code to insert.
        wrap_mode: How to wrap the snippet (RAW, INLINE, or BLOCK).
        selected_text: Optional text currently selected in the editor.

    Returns:
        Formatted text ready for insertion.
    """
    snippet = latex_snippet.strip()

    # If user has text selected and the snippet has empty braces `{}`, place selection in first brace
    if selected_text.strip() and "{}" in snippet:
        snippet = snippet.replace("{}", f"{{{selected_text.strip()}}}", 1)

    if wrap_mode == MathWrapMode.INLINE:
        return f"${snippet}$"
    elif wrap_mode == MathWrapMode.BLOCK:
        return f"$$\n{snippet}\n$$"
    else:  # RAW
        return snippet


def calculate_symbol_insertion(
    symbol: MathSymbol,
    wrap_mode: MathWrapMode = MathWrapMode.RAW,
    selected_text: str = "",
) -> InsertionResult:
    """Compute the insertion text and final cursor offset for a MathSymbol.

    Args:
        symbol: The MathSymbol selected by the user.
        wrap_mode: Target wrap mode (RAW, INLINE, or BLOCK).
        selected_text: Optional active editor text selection.

    Returns:
        InsertionResult with formatted text and cursor positioning.
    """
    formatted_text = format_math_snippet(
        symbol.latex_snippet,
        wrap_mode=wrap_mode,
        selected_text=selected_text,
    )

    offset = symbol.cursor_offset

    # Adjust offset for wrapping delimiters if no selection was injected
    if not selected_text.strip():
        if wrap_mode == MathWrapMode.INLINE:
            # Move cursor 1 character left (before closing $)
            offset = offset - 1 if offset != 0 else -1
        elif wrap_mode == MathWrapMode.BLOCK:
            # Move cursor 3 characters left (before \n$$)
            offset = offset - 3 if offset != 0 else -3

    was_wrapped = bool(selected_text.strip())
    return InsertionResult(
        text_to_insert=formatted_text,
        cursor_offset_from_end=offset,
        was_selection_wrapped=was_wrapped,
    )


def wrap_selection_in_math(
    selected_text: str,
    is_block: bool = False,
) -> InsertionResult:
    """Wrap an existing text selection directly in LaTeX delimiters ($ or $$).

    Args:
        selected_text: Text selected in the editor.
        is_block: If True wrap in $$...$$, otherwise $...$.

    Returns:
        InsertionResult with wrapped text and cursor at end.
    """
    cleaned = selected_text.strip()
    if is_block:
        text = f"$$\n{cleaned}\n$$"
    else:
        text = f"${cleaned}$"

    return InsertionResult(
        text_to_insert=text,
        cursor_offset_from_end=0,
        was_selection_wrapped=True,
    )
