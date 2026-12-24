# SPDX-License-Identifier: GPL-3.0-only
"""Colors for the code inside fenced blocks: Python and C (no Qt).

A block opened with ``` ```python ``` or ``` ```c ``` is colored by this module, one line at a
time, like the rest of the highlighter. Some things span lines (a ``\"\"\"`` string in Python, a
``/* */`` comment in C), so a scan receives and returns a small ``sub`` number: ``0`` when
nothing is open at the end of the line. A block with no language, or with a language that is not
listed here, is simply not colored.

Nothing here changes the text of a note: it only says which stretches are keywords, strings,
comments, numbers or well-known names.
"""

from __future__ import annotations

import keyword
import re

PYTHON = 1
C = 2

# What the user may write after the fence, in lower case.
_ALIASES = {
    "python": PYTHON,
    "py": PYTHON,
    "python3": PYTHON,
    "c": C,
    "h": C,
}

# Style names handed to the highlighter (it decides the colors).
KEYWORD = "code_keyword"
STRING = "code_string"
COMMENT = "code_comment"
NUMBER = "code_number"
BUILTIN = "code_builtin"

Span = tuple[int, int, str]  # (start, length, style)


def _words(text: str) -> frozenset[str]:
    """The words of a text separated by spaces (keeps long word lists easy to read and edit)."""
    return frozenset(text.split())


_PY_KEYWORDS = frozenset(keyword.kwlist)  # True, False, None, def, class, ...
_PY_BUILTINS = _words(
    "abs all any bin bool bytes callable chr dict dir divmod enumerate filter float "
    "format frozenset getattr hasattr hash hex id input int isinstance issubclass iter "
    "len list map max min next object oct open ord pow print range repr reversed round "
    "set setattr slice sorted str sum super tuple type vars zip Exception ValueError "
    "TypeError KeyError IndexError OSError self cls"
)
_PY_STRING_PREFIXES = frozenset({"r", "b", "u", "f", "br", "rb", "fr", "rf"})
_PY_SUB_DOUBLE, _PY_SUB_SINGLE = 1, 2  # inside a triple-quoted string

_C_KEYWORDS = _words(
    "auto break case const continue default do else enum extern for goto if inline "
    "register restrict return sizeof static struct switch typedef union volatile while"
)
_C_TYPES = _words(
    "void char short int long float double signed unsigned bool _Bool size_t ssize_t FILE "
    "NULL int8_t int16_t int32_t int64_t uint8_t uint16_t uint32_t uint64_t uintptr_t "
    "intptr_t ptrdiff_t true false"
)
_C_SUB_COMMENT = 1  # inside a /* ... */ comment

_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_NUMBER = re.compile(
    r"0[xX][0-9a-fA-F_]+[uUlL]*"
    r"|0[bB][01_]+[uUlL]*"
    r"|(?:\d[\d_]*\.?[\d_]*|\.\d[\d_]*)(?:[eE][+-]?\d+)?[jJfFuUlL]*"
)
_C_DIRECTIVE = re.compile(r"^\s*#\s*[A-Za-z_]+")
_C_ANGLE_INCLUDE = re.compile(r"\s*<[^>\n]*>")


def language_from_fence(line: str) -> int:
    """The language named after the opening fence of a code block, or 0 if none is known.

    ``` ```python ``` -> Python, ``` ```c ``` -> C, and also ``` ``` python title ``` (only the
    first word counts), in any letter case.
    """
    stripped = line.strip()
    fence = stripped[:3]
    if fence not in ("```", "'''"):
        return 0
    info = stripped[3:].lstrip("`'").strip().split(maxsplit=1)
    return _ALIASES.get(info[0].lower(), 0) if info else 0


def _string_end(text: str, start: int, quote: str) -> int:
    """Index just after the quote that closes the string, or -1 if the line ends first.

    ``start`` is the first character after the opening quote. A backslash protects the
    character after it, so ``"a\\"b"`` is one string.
    """
    index = start
    while index < len(text):
        if text[index] == "\\":
            index += 2
            continue
        if text.startswith(quote, index):
            return index + len(quote)
        index += 1
    return -1


def _scan_python(text: str, sub: int) -> tuple[list[Span], int]:
    """Find what to color in one Python line; ``sub`` says if a triple quote is still open."""
    spans: list[Span] = []
    index = 0
    # A triple-quoted string from an earlier line may end on this one.
    if sub:
        quote = '"""' if sub == _PY_SUB_DOUBLE else "'''"
        end = _string_end(text, 0, quote)
        if end < 0:
            return ([(0, len(text), STRING)] if text else []), sub
        spans.append((0, end, STRING))
        index = end
    while index < len(text):
        char = text[index]
        if char == "#":
            spans.append((index, len(text) - index, COMMENT))
            break
        word = _WORD.match(text, index)
        if word:
            name, after = word.group(), word.end()
            # A word like r, b or f right before a quote is a string prefix, not a name.
            is_prefix = name.lower() in _PY_STRING_PREFIXES and text[after : after + 1] in (
                "'",
                '"',
            )
            if is_prefix:
                index, open_sub = _python_string(text, index, after, spans)
                if open_sub:
                    return spans, open_sub
                continue
            if name in _PY_KEYWORDS:
                spans.append((index, len(name), KEYWORD))
            elif name in _PY_BUILTINS:
                spans.append((index, len(name), BUILTIN))
            index = after
            continue
        if char in "'\"":
            index, open_sub = _python_string(text, index, index, spans)
            if open_sub:
                return spans, open_sub
            continue
        number = _NUMBER.match(text, index) if char.isdigit() or char == "." else None
        if number:
            spans.append((index, number.end() - index, NUMBER))
            index = number.end()
            continue
        index += 1
    return spans, 0


def _python_string(text: str, start: int, quote_at: int, spans: list[Span]) -> tuple[int, int]:
    """Color the string that begins at ``start`` (its opening quote is at ``quote_at``).

    Returns ``(index after the string, open_sub)``. ``open_sub`` is not 0 only for a
    triple-quoted string that goes on in the next line (the rest of this line is colored).
    """
    triple = text[quote_at : quote_at + 3]
    quote = triple if triple in ('"""', "'''") else text[quote_at]
    end = _string_end(text, quote_at + len(quote), quote)
    if end >= 0:
        spans.append((start, end - start, STRING))
        return end, 0
    # Not closed on this line: a one-quote string simply ends with the line.
    spans.append((start, len(text) - start, STRING))
    if len(quote) == 1:
        return len(text), 0
    return len(text), _PY_SUB_DOUBLE if quote == '"""' else _PY_SUB_SINGLE


def _c_directive(text: str, index: int, spans: list[Span]) -> int:
    """Color ``#include``, ``#define``... at the start of a line; return where scanning goes on."""
    directive = _C_DIRECTIVE.match(text, index)
    if not directive:
        return index
    hash_at = text.index("#", directive.start())
    spans.append((hash_at, directive.end() - hash_at, KEYWORD))
    angle = (
        _C_ANGLE_INCLUDE.match(text, directive.end()) if "include" in directive.group() else None
    )
    if angle:  # <stdio.h> is shown like a string
        bracket = angle.start() + angle.group().index("<")
        spans.append((bracket, angle.end() - bracket, STRING))
        return angle.end()
    return directive.end()


def _scan_c(text: str, sub: int) -> tuple[list[Span], int]:
    """Find what to color in one C-like line; ``sub`` says if a block comment is still open."""
    spans: list[Span] = []
    index = 0
    if sub == _C_SUB_COMMENT:  # a /* comment from an earlier line
        end = text.find("*/")
        if end < 0:
            return ([(0, len(text), COMMENT)] if text else []), sub
        spans.append((0, end + 2, COMMENT))
        index = end + 2
    index = _c_directive(text, index, spans)
    while index < len(text):
        char = text[index]
        if text.startswith("//", index):
            spans.append((index, len(text) - index, COMMENT))
            break
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            if end < 0:
                spans.append((index, len(text) - index, COMMENT))
                return spans, _C_SUB_COMMENT
            spans.append((index, end + 2 - index, COMMENT))
            index = end + 2
            continue
        if char in "\"'":
            end = _string_end(text, index + 1, char)
            end = len(text) if end < 0 else end  # an open string stops at the end of the line
            spans.append((index, end - index, STRING))
            index = end
            continue
        word = _WORD.match(text, index)
        if word:
            name = word.group()
            if name in _C_KEYWORDS:
                spans.append((index, len(name), KEYWORD))
            elif name in _C_TYPES:
                spans.append((index, len(name), BUILTIN))
            index = word.end()
            continue
        number = _NUMBER.match(text, index) if char.isdigit() or char == "." else None
        if number:
            spans.append((index, number.end() - index, NUMBER))
            index = number.end()
            continue
        index += 1
    return spans, 0


def scan_code_line(text: str, language: int, sub: int = 0) -> tuple[list[Span], int]:
    """Color one line of code.

    Args:
        text: The line (no newline).
        language: ``PYTHON`` or ``C`` (anything else gives no spans).
        sub: What the previous line left open (``0`` = nothing).

    Returns:
        ``(spans, new_sub)`` where each span is ``(start, length, style)``.
    """
    if language == PYTHON:
        return _scan_python(text, sub)
    if language == C:
        return _scan_c(text, sub)
    return [], 0
