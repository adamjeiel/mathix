# SPDX-License-Identifier: GPL-3.0-only
"""Find the Markdown pieces of one line of text, without Qt.

``scan_line`` says WHICH parts of a line are headings, bold, italic, math, code,
links... and the highlighter (editor/widgets/highlighter.py) turns each style
name into real fonts and colors. Keeping the "what is this text" logic here,
free of Qt, means it is fully covered by plain unit tests.

Some things span several lines (``` code fences and $$ math blocks), so the
scan receives and returns a small ``state`` number, exactly like Qt's
QSyntaxHighlighter block states.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

NORMAL = 0
IN_CODE_BLOCK = 1
IN_MATH_BLOCK = 2


@dataclass(frozen=True, slots=True)
class StyledSpan:
    """A piece of the line (``start`` and ``length`` in characters) with a style name."""

    start: int
    length: int
    style: str


_HEADING = re.compile(r"^(#{1,6})\s+\S")
_LIST = re.compile(r"^\s*([-*+]|\d+[.)])\s")
_QUOTE = re.compile(r"^\s*>")
_CODE = re.compile(r"`[^`\n]+`")
_MATH_DISPLAY = re.compile(r"\$\$.+?\$\$")
# "$...$" must not start/end with a space and the closing "$" must not be
# followed by a digit, so prices like "costs $5 and $10" are not math.
_MATH_INLINE = re.compile(r"(?<![\\$])\$(?![\s$]).+?(?<![\s\\$])\$(?![\d$])")
_INTERNAL_LINK = re.compile(r"\[\[[^\]\n]+\]\]")
_EXTERNAL_LINK = re.compile(r"\[[^\]\n]+\]\([^)\n]+\)")

# (pattern, style, length of each delimiter). Order matters: the longest first.
_EMPHASIS = (
    (re.compile(r"\*\*\*(?=\S)(.+?)(?<=\S)\*\*\*"), "bold_italic", 3),
    (re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*"), "bold", 2),
    (re.compile(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)"), "bold", 2),
    (re.compile(r"(?<!\*)\*(?![\s*])(.+?)(?<![\s*])\*(?!\*)"), "italic", 1),
    (re.compile(r"(?<![\w_])_(?![\s_])(.+?)(?<![\s_])_(?![\w_])"), "italic", 1),
    (re.compile(r"~~(?=\S)(.+?)(?<=\S)~~"), "strike", 2),
)


def _overlaps(start: int, end: int, taken: list[tuple[int, int]]) -> bool:
    return any(start < t_end and end > t_start for t_start, t_end in taken)


def _scan_code_block(text: str, state: int) -> tuple[list[StyledSpan], int]:
    """A line that is part of a ``` fenced code block (fences included)."""
    is_fence = text.strip().startswith("```")
    if state == NORMAL:  # opening fence
        new_state = IN_CODE_BLOCK
    else:
        new_state = NORMAL if is_fence else IN_CODE_BLOCK
    spans = [StyledSpan(0, len(text), "code_block")] if text else []
    return spans, new_state


def _scan_math_block(text: str, state: int) -> tuple[list[StyledSpan], int]:
    """A line that is part of a multi-line $$ ... $$ block."""
    if state == NORMAL:  # opening "$$"
        new_state = IN_MATH_BLOCK
    else:
        new_state = NORMAL if "$$" in text else IN_MATH_BLOCK
    spans = [StyledSpan(0, len(text), "math_block")] if text else []
    return spans, new_state


def _scan_inline(text: str) -> list[StyledSpan]:
    """Everything inside a normal line: lists, quotes, code, math, emphasis, links."""
    spans: list[StyledSpan] = []

    if _QUOTE.match(text):
        spans.append(StyledSpan(0, len(text), "quote"))
    list_match = _LIST.match(text)
    if list_match:
        spans.append(StyledSpan(list_match.start(1), len(list_match.group(1)), "list_marker"))

    # Code and math first: nothing else is interpreted inside them.
    masked: list[tuple[int, int]] = []
    for pattern, style in (
        (_CODE, "code_inline"),
        (_MATH_DISPLAY, "math_inline"),
        (_MATH_INLINE, "math_inline"),
    ):
        for match in pattern.finditer(text):
            if not _overlaps(match.start(), match.end(), masked):
                masked.append((match.start(), match.end()))
                spans.append(StyledSpan(match.start(), match.end() - match.start(), style))

    for pattern, style in ((_INTERNAL_LINK, "link"), (_EXTERNAL_LINK, "external_link")):
        for match in pattern.finditer(text):
            if not _overlaps(match.start(), match.end(), masked):
                spans.append(StyledSpan(match.start(), match.end() - match.start(), style))

    # Emphasis: "***" blocks hide what is inside them from the smaller patterns.
    for pattern, style, size in _EMPHASIS:
        for match in pattern.finditer(text):
            start, end = match.start(), match.end()
            if _overlaps(start, end, masked):
                continue
            spans.append(StyledSpan(start, end - start, style))
            spans.append(StyledSpan(start, size, "marker"))
            spans.append(StyledSpan(end - size, size, "marker"))
            if style == "bold_italic":
                masked.append((start, end))
    return spans


def scan_line(text: str, state: int = NORMAL) -> tuple[list[StyledSpan], int]:
    """Describe one line.

    Args:
        text: The line (no newline).
        state: ``NORMAL``, ``IN_CODE_BLOCK`` or ``IN_MATH_BLOCK``: what the
            previous line left open.

    Returns:
        ``(spans, new_state)``. Spans are listed so that applying them in order
        (later ones add to earlier ones) gives the right result: for example a
        bold span first and then its dimmed ``**`` markers.
    """
    stripped = text.strip()
    if state == IN_CODE_BLOCK or stripped.startswith("```"):
        return _scan_code_block(text, state)
    if state == IN_MATH_BLOCK or (stripped.startswith("$$") and stripped.count("$$") == 1):
        return _scan_math_block(text, state)

    heading = _HEADING.match(text)
    if heading:
        return [StyledSpan(0, len(text), f"h{len(heading.group(1))}")], NORMAL
    return _scan_inline(text), NORMAL
