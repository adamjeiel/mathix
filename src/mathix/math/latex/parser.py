# SPDX-License-Identifier: GPL-3.0-only
"""LaTeX parsing and validation utilities for Mathix.

This module handles the extraction, syntax checking, and normalization of LaTeX
mathematical expressions in note content. It operates completely offline,
verifying structural correctness (e.g. balanced braces, matched environments)
and preparing expressions for rendering without relying on network APIs or external
compilers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class LaTeXKind(Enum):
    """Classification of LaTeX math expressions."""

    INLINE = "inline"  # Single $...$ or \(...\)
    BLOCK = "block"  # Double $$...$$ or \[...\] or \begin{...}...\end{...}


@dataclass(frozen=True, slots=True)
class LaTeXValidationResult:
    """Result of a syntax check on a LaTeX expression."""

    is_valid: bool
    error_message: str = ""
    error_position: int = -1


@dataclass(frozen=True, slots=True)
class ExtractedLaTeX:
    """Extracted LaTeX expression with positional metadata."""

    latex: str
    kind: LaTeXKind
    start_pos: int
    end_pos: int
    raw_text: str


def validate_latex_syntax(latex: str) -> LaTeXValidationResult:  # noqa: PLR0911, PLR0912
    r"""Validate structural syntax of a LaTeX math string.

    Checks:
    - Balanced braces `{}` (accounting for escaped `\{` and `\}`).
    - Balanced brackets `[]` (accounting for escaped `\[` and `\]`).
    - Matched `\\begin{env}` and `\\end{env}` blocks.

    Args:
        latex: Raw LaTeX string to validate.

    Returns:
        LaTeXValidationResult indicating validity and error details if invalid.
    """
    cleaned = latex.strip()
    if not cleaned:
        return LaTeXValidationResult(is_valid=True)

    # 1. Check brace balance ({ and }), ignoring escaped braces \{ and \}
    brace_depth = 0
    in_escape = False
    for idx, char in enumerate(cleaned):
        if in_escape:
            in_escape = False
            continue

        if char == "\\":
            in_escape = True
            continue

        if char == "{":
            brace_depth += 1
        elif char == "}":
            brace_depth -= 1
            if brace_depth < 0:
                return LaTeXValidationResult(
                    is_valid=False,
                    error_message="Unmatched closing brace '}'",
                    error_position=idx,
                )

    if brace_depth > 0:
        return LaTeXValidationResult(
            is_valid=False,
            error_message=f"Unclosed brace '{{' ({brace_depth} remaining)",
            error_position=len(cleaned) - 1,
        )

    # 2. Check bracket balance ([ and ]), ignoring escaped brackets \[ and \]
    bracket_depth = 0
    in_escape = False
    for idx, char in enumerate(cleaned):
        if in_escape:
            in_escape = False
            continue

        if char == "\\":
            in_escape = True
            continue

        if char == "[":
            bracket_depth += 1
        elif char == "]":
            bracket_depth -= 1
            if bracket_depth < 0:
                return LaTeXValidationResult(
                    is_valid=False,
                    error_message="Unmatched closing bracket ']'",
                    error_position=idx,
                )

    if bracket_depth > 0:
        return LaTeXValidationResult(
            is_valid=False,
            error_message=f"Unclosed bracket '[' ({bracket_depth} remaining)",
            error_position=len(cleaned) - 1,
        )

    # 3. Check matched \begin{env} ... \end{env}
    env_stack: list[str] = []
    env_pattern = re.compile(r"\\(begin|end)\s*\{([a-zA-Z0-9_*]+)\}")
    for match in env_pattern.finditer(cleaned):
        cmd, env_name = match.group(1), match.group(2)
        if cmd == "begin":
            env_stack.append(env_name)
        elif cmd == "end":
            if not env_stack:
                return LaTeXValidationResult(
                    is_valid=False,
                    error_message=f"Unexpected \\end{{{env_name}}} without matching \\begin",
                    error_position=match.start(),
                )
            expected = env_stack.pop()
            if expected != env_name:
                return LaTeXValidationResult(
                    is_valid=False,
                    error_message=(
                        f"Environment mismatch: expected \\end{{{expected}}}, "
                        f"found \\end{{{env_name}}}"
                    ),
                    error_position=match.start(),
                )

    if env_stack:
        unclosed_env = env_stack[-1]
        return LaTeXValidationResult(
            is_valid=False,
            error_message=f"Unclosed environment \\begin{{{unclosed_env}}}",
            error_position=len(cleaned) - 1,
        )

    return LaTeXValidationResult(is_valid=True)


def normalize_latex(latex: str, *, is_block: bool = False) -> str:
    """Clean and normalize a LaTeX string for rendering or insertion.

    Trims leading/trailing whitespace, strips redundant outer delimiters if present,
    and formats block expressions with consistent spacing.

    Args:
        latex: Raw LaTeX snippet.
        is_block: Whether the output is intended to be a block math expression.

    Returns:
        Normalized LaTeX string.
    """
    text = latex.strip()

    # Strip outer $ or $$ delimiters if user passed a pre-wrapped expression
    if text.startswith("$$") and text.endswith("$$") and len(text) >= 4:
        text = text[2:-2].strip()
    elif text.startswith("$") and text.endswith("$") and len(text) >= 2:
        text = text[1:-1].strip()
    elif text.startswith(r"\(") and text.endswith(r"\)") and len(text) >= 4:
        text = text[2:-2].strip()
    elif text.startswith(r"\[") and text.endswith(r"\]") and len(text) >= 4:
        text = text[2:-2].strip()

    if is_block:
        # Normalize block formatting
        lines = [line.rstrip() for line in text.splitlines()]
        return "\n".join(lines).strip()

    # Collapse internal multiline whitespace for inline expressions
    return re.sub(r"\s+", " ", text).strip()


def extract_all_latex(text: str) -> list[ExtractedLaTeX]:
    r"""Find all LaTeX expressions in note text with their positions.

    Handles $$...$$, $...$, \[...\], and \(...\).

    Args:
        text: Source text containing potential math blocks/inlines.

    Returns:
        List of ExtractedLaTeX objects ordered by start position.
    """
    results: list[ExtractedLaTeX] = []

    # Regex for $$...$$
    block_double_dollar = re.compile(r"\$\$(.+?)\$\$", re.DOTALL)
    # Regex for \[...\]
    block_brackets = re.compile(r"\\\[(.+?)\\\]", re.DOTALL)
    # Regex for \(...\)
    inline_parens = re.compile(r"\\\((.+?)\\\)", re.DOTALL)
    # Regex for $...$
    inline_single_dollar = re.compile(r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)")

    # Keep track of covered character spans to prevent overlapping matches
    covered_spans: list[tuple[int, int]] = []

    def is_covered(start: int, end: int) -> bool:
        for c_start, c_end in covered_spans:
            if not (end <= c_start or start >= c_end):
                return True
        return False

    # 1. Search block double dollars $$...$$
    for m in block_double_dollar.finditer(text):
        start, end = m.span()
        if not is_covered(start, end):
            covered_spans.append((start, end))
            results.append(
                ExtractedLaTeX(
                    latex=m.group(1).strip(),
                    kind=LaTeXKind.BLOCK,
                    start_pos=start,
                    end_pos=end,
                    raw_text=m.group(0),
                )
            )

    # 2. Search block brackets \[...\]
    for m in block_brackets.finditer(text):
        start, end = m.span()
        if not is_covered(start, end):
            covered_spans.append((start, end))
            results.append(
                ExtractedLaTeX(
                    latex=m.group(1).strip(),
                    kind=LaTeXKind.BLOCK,
                    start_pos=start,
                    end_pos=end,
                    raw_text=m.group(0),
                )
            )

    # 3. Search inline parens \(...\)
    for m in inline_parens.finditer(text):
        start, end = m.span()
        if not is_covered(start, end):
            covered_spans.append((start, end))
            results.append(
                ExtractedLaTeX(
                    latex=m.group(1).strip(),
                    kind=LaTeXKind.INLINE,
                    start_pos=start,
                    end_pos=end,
                    raw_text=m.group(0),
                )
            )

    # 4. Search inline single dollar $...$
    for m in inline_single_dollar.finditer(text):
        start, end = m.span()
        if not is_covered(start, end):
            covered_spans.append((start, end))
            results.append(
                ExtractedLaTeX(
                    latex=m.group(1).strip(),
                    kind=LaTeXKind.INLINE,
                    start_pos=start,
                    end_pos=end,
                    raw_text=m.group(0),
                )
            )

    # Sort by start_pos ascending
    results.sort(key=lambda x: x.start_pos)
    return results
