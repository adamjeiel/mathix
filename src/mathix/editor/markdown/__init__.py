# SPDX-License-Identifier: GPL-3.0-only
"""Markdown parsing utilities for Mathix.

This module provides pure functions for parsing Markdown text into structured
data and for extracting/transforming specific elements (internal links, math
expressions, etc.). It has no dependencies on Qt or the filesystem, making it
trivially testable in isolation."""

from __future__ import annotations

from mathix.editor.markdown.elements import (
    HeadingLevel,
    InternalLink,
    MathExpression,
    ParsedHeading,
)
from mathix.editor.markdown.extract import (
    extract_bold_text,
    extract_external_links,
    extract_headings,
    extract_internal_links,
    extract_list_items,
    extract_math_expressions,
    resolve_internal_link_target,
    strip_markdown_formatting,
)

__all__ = [
    "HeadingLevel",
    "InternalLink",
    "MathExpression",
    "ParsedHeading",
    "extract_bold_text",
    "extract_external_links",
    "extract_headings",
    "extract_internal_links",
    "extract_list_items",
    "extract_math_expressions",
    "resolve_internal_link_target",
    "strip_markdown_formatting",
]
