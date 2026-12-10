# SPDX-License-Identifier: GPL-3.0-only
"""The words and numbers shown in the status bar (plain functions, no Qt).

Keeping them out of the window class makes them easy to test and to translate: this is
the only place that decides what the status bar says.
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path

from mathix.i18n import tr, tr_plural
from mathix.ui.themes.active import active_tokens
from mathix.ui.themes.tokens import Tokens


class SaveState(Enum):
    """Whether the open note is safely on disk."""

    SAVED = "saved"
    EDITING = "editing"
    FAILED = "failed"


def count_words(text: str) -> int:
    """Number of words (runs of non-space characters) in ``text``."""
    return len(text.split())


def format_words(count: int) -> str:
    """ "1 word" / "12 words"."""
    return tr_plural("status.words", count)


def format_cursor(line: int, column: int) -> str:
    """ "Ln 3, Col 14" (both counted from 1)."""
    return tr("status.cursor", line=line, column=column)


def display_path(note: Path | None, library_root: Path | None) -> str:
    """Path of the open note relative to its library, e.g. "Calculus/Limits.md"."""
    if note is None:
        return tr("status.no_note")
    if library_root is not None:
        try:
            return note.relative_to(library_root).as_posix()
        except ValueError:
            pass  # the note lives outside the library: show it by name only
    return note.name


def _label(state: SaveState) -> str:
    return {
        SaveState.SAVED: tr("status.saved"),
        SaveState.EDITING: tr("status.editing"),
        SaveState.FAILED: tr("status.failed"),
    }[state]


def save_badge(state: SaveState, tokens: Tokens | None = None) -> str:
    """Small rich-text label: a colored dot followed by the state's name.

    Uses the colors of the theme on screen unless ``tokens`` are given.
    """
    tokens = tokens or active_tokens()
    color = {
        SaveState.SAVED: tokens.success,
        SaveState.EDITING: tokens.accent,
        SaveState.FAILED: tokens.danger,
    }[state]
    return f'<span style="color:{color}">●</span> {_label(state)}'
