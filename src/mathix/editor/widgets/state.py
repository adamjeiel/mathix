# SPDX-License-Identifier: GPL-3.0-only
"""Plain data describing the editor state (no Qt)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EditorState:
    """Serializable editor state for persistence."""

    content: str
    cursor_position: int
    scroll_position: int
