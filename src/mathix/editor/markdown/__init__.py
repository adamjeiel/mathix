# SPDX-License-Identifier: GPL-3.0-only
"""Markdown parsing utilities for Mathix.

This module provides pure functions for parsing Markdown text into structured
data and for extracting/transforming specific elements (internal links, math
expressions, etc.). It has no dependencies on Qt or the filesystem, making it
trivially testable in isolation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional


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


# ---------------------------------------------------------------------------
# Regex patterns (compiled once at module load)
# ---------------------------------------------------------------------------

# Headings: # Heading, ## Heading, etc. (up to 6 #)
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)

# Internal links: [[Note Name]] - note name can contain most chars except ] and |
_INTERNAL_LINK_RE = re.compile(r"\[\[([^\]]+)\]\]")

# Math block: $$...$$ (can span multiple lines)
_MATH_BLOCK_RE = re.compile(r"\$\$(.+?)\$\$", re.DOTALL)

# Math inline: $...$ (single line, not preceded by another $)
_MATH_INLINE_RE = re.compile(r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)")

# Bold: **text** or __text__
_BOLD_RE = re.compile(r"(\*\*|__)(.+?)\1")

# Unordered list items: - item, * item, + item
_LIST_ITEM_RE = re.compile(r"^[\s]*[-*+]\s+(.+)$", re.MULTILINE)

# Ordered list items: 1. item, 2. item
_ORDERED_LIST_RE = re.compile(r"^[\s]*\d+\.\s+(.+)$", re.MULTILINE)

# External links: [text](url)
_EXTERNAL_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


# ---------------------------------------------------------------------------
# Public parsing functions
# ---------------------------------------------------------------------------


def extract_headings(text: str) -> list[ParsedHeading]:
    """Extract all headings from Markdown text.

    Args:
        text: Markdown source text.

    Returns:
        List of ParsedHeading in order of appearance.
    """
    headings = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        match = _HEADING_RE.match(line)
        if match:
            level = HeadingLevel(len(match.group(1)))
            headings.append(
                ParsedHeading(
                    level=level,
                    text=match.group(2).strip(),
                    line_number=i + 1,
                    raw_line=line,
                )
            )
    return headings


def extract_internal_links(text: str) -> list[InternalLink]:
    """Extract all internal links [[Note Name]] from Markdown text.

    Args:
        text: Markdown source text.

    Returns:
        List of InternalLink in order of appearance.
    """
    links = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        for match in _INTERNAL_LINK_RE.finditer(line):
            links.append(
                InternalLink(
                    target=match.group(1).strip(),
                    line_number=i + 1,
                    column=match.start() + 1,  # 1-based column
                    raw_text=match.group(0),
                )
            )
    return links


def extract_math_expressions(text: str) -> list[MathExpression]:
    """Extract all LaTeX math expressions (inline $...$ and block $$...$$).

    Args:
        text: Markdown source text.

    Returns:
        List of MathExpression in order of appearance (block first, then inline).
    """
    expressions = []

    # Block math first ($$...$$)
    for match in _MATH_BLOCK_RE.finditer(text):
        # Calculate line number
        line_no = text[: match.start()].count("\n") + 1
        # Calculate column (1-based)
        last_newline = text.rfind("\n", 0, match.start())
        column = match.start() - last_newline
        expressions.append(
            MathExpression(
                latex=match.group(1).strip(),
                is_block=True,
                line_number=line_no,
                column=column,
                raw_text=match.group(0),
            )
        )

    # Inline math ($...$)
    for match in _MATH_INLINE_RE.finditer(text):
        line_no = text[: match.start()].count("\n") + 1
        last_newline = text.rfind("\n", 0, match.start())
        column = match.start() - last_newline
        expressions.append(
            MathExpression(
                latex=match.group(1).strip(),
                is_block=False,
                line_number=line_no,
                column=column,
                raw_text=match.group(0),
            )
        )

    return expressions


def extract_bold_text(text: str) -> list[tuple[str, int, int]]:
    """Extract bold text segments (**text** or __text__).

    Returns:
        List of (text, line_number, column) tuples.
    """
    results = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        for match in _BOLD_RE.finditer(line):
            results.append((match.group(2), i + 1, match.start() + 1))
    return results


def extract_list_items(text: str) -> list[tuple[str, int, bool]]:
    """Extract list items (both unordered and ordered).

    Returns:
        List of (text, line_number, is_ordered) tuples.
    """
    results = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        # Unordered
        match = _LIST_ITEM_RE.match(line)
        if match:
            results.append((match.group(1).strip(), i + 1, False))
            continue
        # Ordered
        match = _ORDERED_LIST_RE.match(line)
        if match:
            results.append((match.group(1).strip(), i + 1, True))
    return results


def extract_external_links(text: str) -> list[tuple[str, str, int, int]]:
    """Extract external links [text](url).

    Returns:
        List of (text, url, line_number, column) tuples.
    """
    results = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        for match in _EXTERNAL_LINK_RE.finditer(line):
            results.append((match.group(1), match.group(2), i + 1, match.start() + 1))
    return results


def resolve_internal_link_target(target: str, library_notes: dict[str, str]) -> Optional[str]:
    """Resolve an internal link target to a note ID.

    Args:
        target: The note name from [[Note Name]].
        library_notes: Mapping of note title (lowercase) -> note ID.

    Returns:
        The note ID if found, None otherwise.
    """
    # Case-insensitive lookup
    normalized = target.strip().lower()
    return library_notes.get(normalized)


def strip_markdown_formatting(text: str) -> str:
    """Return plain text with basic Markdown formatting removed.

    This is a best-effort function for search snippets, not a full renderer.
    """
    # Remove bold
    text = _BOLD_RE.sub(r"\2", text)
    # Remove internal links, keep target
    text = _INTERNAL_LINK_RE.sub(r"\1", text)
    # Remove external links, keep text
    text = _EXTERNAL_LINK_RE.sub(r"\1", text)
    # Remove math delimiters
    text = _MATH_BLOCK_RE.sub(r"\1", text)
    text = _MATH_INLINE_RE.sub(r"\1", text)
    # Remove heading markers
    text = _HEADING_RE.sub(r"\2", text)
    return text
