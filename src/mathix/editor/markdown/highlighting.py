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

from mathix.editor.markdown.code_languages import language_from_fence, scan_code_line

NORMAL = 0
IN_CODE_BLOCK = 1
IN_MATH_BLOCK = 2
IN_APOSTROPHE_BLOCK = 3  # a block fenced with ''' (easy to type on any keyboard)

# A state is ONE whole number (Qt keeps it for every line). The lowest 4 bits say what kind of
# block is open (the constants above); a code block that names a language also carries that
# language (next 4 bits) and what its code left open, like a Python """ string or a C /* comment
# (the rest). Plain states, with no language, are exactly the constants above.
_KIND_MASK = 0xF
_LANGUAGE_SHIFT = 4
_SUB_SHIFT = 8


def block_kind(state: int) -> int:
    """What kind of block a state means: ``NORMAL``, ``IN_CODE_BLOCK``, ``IN_MATH_BLOCK``..."""
    return state & _KIND_MASK


def _code_state(kind: int, language: int, sub: int) -> int:
    return kind | (language << _LANGUAGE_SHIFT) | (sub << _SUB_SHIFT)


@dataclass(frozen=True, slots=True)
class StyledSpan:
    """A piece of the line (``start`` and ``length`` in characters) with a style name."""

    start: int
    length: int
    style: str


_HEADING = re.compile(r"^(#{1,6})\s+\S")
_LIST = re.compile(r"^\s*([-*+]|\d+[.)])\s")
_QUOTE = re.compile(r"^\s*>")
_QUOTE_MARKS = re.compile(r"^\s*((?:>[ \t]?)+)")
_TASK = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(\[([ xX])\])(?:\s|$)")
_RULE = re.compile(r"^\s{0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_TABLE_SEPARATOR = re.compile(r"^\s*\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?\s*$")
# Inline code: `code` or 'code'. An apostrophe opens a span only after a space or punctuation
# and closes it before a space or punctuation, so "it's" and "d'água" stay plain text.
# The formula finder keeps its own copy (math/latex/cursor.py); a test compares them.
_CODE = re.compile(r"`[^`\n]+`|(?<![\w'`])'(?![\s'])[^'\n]+?(?<!\s)'(?![\w'])")
# Same rules as the formula finder (math/latex/cursor.py); a test compares them.
_MATH_DISPLAY = re.compile(r"(?<![\\$])\$\$.+?(?<!\\)\$\$")
# "$...$" must not start/end with a space and the closing "$" must not be
# followed by a digit, so prices like "costs $5 and $10" are not math.
_MATH_INLINE = re.compile(r"(?<![\\$])\$(?![\s$]).+?(?<![\s\\$])\$(?![\d$])")
_INTERNAL_LINK = re.compile(r"\[\[[^\]\n]+\]\]")
_EXTERNAL_LINK = re.compile(r"\[[^\]\n]+\]\([^)\n]+\)")
_IMAGE = re.compile(r"!\[[^\]\n]*\]\([^)\n]+\)")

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
    """A line that is part of a ``` fenced code block (fences included).

    When the opening fence names a language (```` ```python ````, ```` ```c ````) the code on the
    lines in between is colored too.
    """
    stripped = text.strip()
    kind = block_kind(state)
    if kind == NORMAL:  # opening fence
        new_kind = IN_APOSTROPHE_BLOCK if stripped.startswith("'''") else IN_CODE_BLOCK
        language = language_from_fence(text)
        spans = [StyledSpan(0, len(text), "code_block")] if text else []
        return spans, _code_state(new_kind, language, 0) if language else new_kind
    closing = "'''" if kind == IN_APOSTROPHE_BLOCK else "```"
    if stripped.startswith(closing):  # the closing fence ends the block, whatever the code says
        return ([StyledSpan(0, len(text), "code_block")] if text else []), NORMAL
    spans = [StyledSpan(0, len(text), "code_block")] if text else []
    language = (state >> _LANGUAGE_SHIFT) & 0xF
    if not language or not text:
        return spans, state
    # Color the code. What the line leaves open (a """ string, a /* comment) goes in the state.
    colored, sub = scan_code_line(text, language, state >> _SUB_SHIFT)
    spans.extend(StyledSpan(start, length, style) for start, length, style in colored)
    return spans, _code_state(kind, language, sub)


def _scan_math_block(text: str, state: int) -> tuple[list[StyledSpan], int]:
    """A line that is part of a multi-line $$ ... $$ block."""
    if state == NORMAL:  # opening "$$"
        new_state = IN_MATH_BLOCK
    else:
        new_state = NORMAL if "$$" in text else IN_MATH_BLOCK
    spans = [StyledSpan(0, len(text), "math_block")] if text else []
    return spans, new_state


def _scan_code_and_math(text: str, spans: list[StyledSpan]) -> list[tuple[int, int]]:
    """Add the code and math spans of a line; return the stretches nothing else may touch."""
    # Code and math first: nothing else is interpreted inside them. Like the formula
    # finder, math is searched in the line with its code blanked out (same length).
    masked: list[tuple[int, int]] = []
    math_taken: list[tuple[int, int]] = []
    without_code = _CODE.sub(lambda match: " " * len(match.group()), text)
    for pattern, style, source in (
        (_CODE, "code_inline", text),
        (_MATH_DISPLAY, "math_inline", without_code),
        (_MATH_INLINE, "math_inline", without_code),
    ):
        for match in pattern.finditer(source):
            if pattern is _MATH_DISPLAY and not match.group()[2:-2].strip():
                continue  # "$$ $$" is not a formula
            # Code is blanked in ``without_code``, so a formula may surround a code span;
            # only formulas and code spans compete with themselves.
            taken = masked if pattern is _CODE else math_taken
            if not _overlaps(match.start(), match.end(), taken):
                taken.append((match.start(), match.end()))
                spans.append(StyledSpan(match.start(), match.end() - match.start(), style))

    masked.extend(math_taken)
    return masked


def _scan_table(text: str, spans: list[StyledSpan], masked: list[tuple[int, int]]) -> None:
    """Table rows: the ``|`` bars are colored and the ``|---|---|`` row is dimmed."""
    stripped = text.strip()
    if "|" not in stripped:
        return
    if _TABLE_SEPARATOR.match(text) and "-" in stripped:
        # Fixed-width letters first, so the bars of every row line up in the same columns.
        spans.append(StyledSpan(0, len(text), "table_row"))
        spans.append(StyledSpan(0, len(text), "table_separator"))
        return
    if stripped.startswith("|") or stripped.endswith("|"):
        spans.append(StyledSpan(0, len(text), "table_row"))
        for index, char in enumerate(text):
            if char == "|" and not _overlaps(index, index + 1, masked):
                spans.append(StyledSpan(index, 1, "table_bar"))


def _scan_line_start(text: str, spans: list[StyledSpan]) -> None:
    """What a line starts with: a quote mark, a list marker, a task box."""
    if _QUOTE.match(text):
        spans.append(StyledSpan(0, len(text), "quote"))
        marks = _QUOTE_MARKS.match(text)
        if marks:
            spans.append(StyledSpan(marks.start(1), len(marks.group(1)), "quote_marker"))
    list_match = _LIST.match(text)
    if list_match:
        spans.append(StyledSpan(list_match.start(1), len(list_match.group(1)), "list_marker"))

    task = _TASK.match(text)
    if task:
        style = "task_done" if task.group(2) in "xX" else "task_box"
        spans.append(StyledSpan(task.start(1), len(task.group(1)), style))


def _scan_inline(text: str) -> list[StyledSpan]:
    """Everything inside a normal line: lists, quotes, code, math, emphasis, links."""
    spans: list[StyledSpan] = []

    _scan_line_start(text, spans)

    masked = _scan_code_and_math(text, spans)
    _scan_table(text, spans, masked)

    # Images first: "![a](b)" also looks like the link "[a](b)", which must not take it over.
    images: list[tuple[int, int]] = []
    for match in _IMAGE.finditer(text):
        if not _overlaps(match.start(), match.end(), masked):
            spans.append(StyledSpan(match.start(), match.end() - match.start(), "image"))
            images.append((match.start(), match.end()))
    for pattern, style in ((_INTERNAL_LINK, "link"), (_EXTERNAL_LINK, "external_link")):
        for match in pattern.finditer(text):
            if not _overlaps(match.start(), match.end(), [*masked, *images]):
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


def _is_one_line_fence(stripped: str) -> bool:
    """``` ```code``` ``` on a single line: inline code, it must not open a block."""
    return len(stripped) > 6 and any(
        stripped.startswith(fence) and stripped.endswith(fence) for fence in ("```", "'''")
    )


def style_runs(spans: list[StyledSpan], length: int) -> list[tuple[int, int, tuple[str, ...]]]:
    """Group a line's characters into runs that share the same styles.

    Returns ``(start, length, styles)`` for every stretch that has at least one style,
    with ``styles`` in the order the spans were listed. The highlighter formats each run
    once instead of every single character.
    """
    per_char: list[list[str]] = [[] for _ in range(length)]
    for span in spans:
        for index in range(max(span.start, 0), min(span.start + span.length, length)):
            per_char[index].append(span.style)
    runs: list[tuple[int, int, tuple[str, ...]]] = []
    for index, styles in enumerate(per_char):
        if not styles:
            continue
        key = tuple(styles)
        if runs:
            last_start, last_length, last_key = runs[-1]
            if last_key == key and last_start + last_length == index:
                runs[-1] = (last_start, last_length + 1, key)
                continue
        runs.append((index, 1, key))
    return runs


def scan_line(text: str, state: int = NORMAL) -> tuple[list[StyledSpan], int]:
    """Describe one line.

    Args:
        text: The line (no newline).
        state: What the previous line left open: ``NORMAL``, or a block state (see
            ``block_kind``). Use the state returned for the previous line as it is.

    Returns:
        ``(spans, new_state)``. Spans are listed so that applying them in order
        (later ones add to earlier ones) gives the right result: for example a
        bold span first and then its dimmed ``**`` markers.
    """
    stripped = text.strip()
    kind = block_kind(state)
    if kind == NORMAL and _is_one_line_fence(stripped):
        start = len(text) - len(text.lstrip())
        return [StyledSpan(start, len(stripped), "code_inline")], NORMAL
    if kind in (IN_CODE_BLOCK, IN_APOSTROPHE_BLOCK) or stripped.startswith(("```", "'''")):
        return _scan_code_block(text, state)
    if kind == IN_MATH_BLOCK or (stripped.startswith("$$") and stripped.count("$$") == 1):
        return _scan_math_block(text, state)

    if _RULE.match(text):
        return [StyledSpan(0, len(text), "hr")], NORMAL
    heading = _HEADING.match(text)
    if heading:
        return [StyledSpan(0, len(text), f"h{len(heading.group(1))}")], NORMAL
    return _scan_inline(text), NORMAL
