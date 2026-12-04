# SPDX-License-Identifier: GPL-3.0-only
"""Plain data objects describing Markdown pieces found in a note.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class HeadingLevel(Enum):
    """Markdown heading levels (1-6)."""

    H1 = 1
    H2 = 2
    H3 = 3
    H4 = 4
    H5 = 5
    H6 = 6


@dataclass(frozen=True, slots=True)
class ParsedHeading:
    """A heading found in Markdown text."""

    level: HeadingLevel
    text: str
    line_number: int
    raw_line: str


@dataclass(frozen=True, slots=True)
class InternalLink:
    """An internal link [[Note Name]] found in Markdown text."""

    target: str  # The note name as written inside [[...]]
    line_number: int
    column: int
    raw_text: str  # The full [[Note Name]] including brackets


@dataclass(frozen=True, slots=True)
class MathExpression:
    """A LaTeX math expression found in Markdown text."""

    latex: str
    is_block: bool  # True for $$...$$, False for $...$
    line_number: int
    column: int
    raw_text: str  # The full expression including delimiters
