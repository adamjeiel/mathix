# SPDX-License-Identifier: GPL-3.0-only
r"""Find the formula (``$...$`` or ``$$...$$``) that the text cursor is in.

A pure function with no Qt, so it is tested with plain strings. The popup asks it
"is the cursor inside a formula?" every time the cursor rests.

The rules for inline math are the ones the editor's highlighter follows, so the popup
opens exactly where the text is colored as math:
- ``$5 and $6`` is not math: the opening ``$`` must not be followed by a space, the
  closing one must not follow a space, and must not be followed by a digit.
- ``\$`` is an escaped dollar sign, never a delimiter.
- ``$...$`` stays on one line; ``$$...$$`` may span lines, but not a blank line.
- Anything inside `code`, 'code' or a fenced block (``` or ''') is not math.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_CODE_BLOCK = re.compile(r"```.*?```|'''.*?'''", re.DOTALL)
# Same rule as the highlighter's inline code (editor/markdown/highlighting.py).
_CODE_SPAN = re.compile(r"`[^`\n]+`|(?<![\w'`])'(?![\s'])[^'\n]+?(?<!\s)'(?![\w'])")
_MATH = re.compile(
    r"(?<![\\$])\$\$(?P<display>.+?)(?<!\\)\$\$"
    r"|(?<![\\$])\$(?![\s$])(?P<inline>[^\n]+?)(?<![\s\\$])\$(?![\d$])",
    re.DOTALL,
)


@dataclass(frozen=True, slots=True)
class FormulaSpan:
    """One formula found in a text. Positions are indexes into that text."""

    start: int  # where the first ``$`` is
    end: int  # just after the last ``$``
    latex: str  # what is between the delimiters, without surrounding spaces
    display: bool  # True for ``$$...$$``


def find_formula_at(text: str, position: int) -> FormulaSpan | None:
    """The formula that contains ``position`` (a cursor index), or ``None``.

    The cursor counts as inside when it is anywhere from just before the opening ``$``
    to just after the closing one, so the preview also shows right after typing the
    closing ``$``. Only the paragraph around the cursor is read, so this stays fast in
    a long note.
    """
    if not 0 <= position <= len(text):
        return None
    start = text.rfind("\n\n", 0, position)
    start = 0 if start == -1 else start + 2
    end = text.find("\n\n", position)
    end = len(text) if end == -1 else end
    paragraph = _hide_code(text[start:end])

    for match in _MATH.finditer(paragraph):
        span_start, span_end = start + match.start(), start + match.end()
        if span_start <= position <= span_end:
            display = match.group("display") is not None
            latex = (match.group("display") if display else match.group("inline")).strip()
            if not latex:
                return None
            return FormulaSpan(span_start, span_end, latex, display)
    return None


def find_all_formulas(text: str) -> list[FormulaSpan]:
    """Every formula in ``text``, in order (same rules as :func:`find_formula_at`).

    Used by the read-only preview, which draws all formulas of a note at once. Formulas with
    nothing between the delimiters (``$$$$``) are skipped.
    """
    spans: list[FormulaSpan] = []
    for match in _MATH.finditer(_hide_code(text)):
        display = match.group("display") is not None
        latex = (match.group("display") if display else match.group("inline")).strip()
        if latex:
            spans.append(FormulaSpan(match.start(), match.end(), latex, display))
    return spans


def _hide_code(text: str) -> str:
    """Blank out code (same length, so positions stay valid) so ``$`` inside it is ignored."""
    for pattern in (_CODE_BLOCK, _CODE_SPAN):
        text = pattern.sub(lambda match: " " * len(match.group()), text)
    return text


def utf16_to_index(text: str, qt_position: int) -> int:
    """Turn a Qt cursor position (UTF-16 units) into an index into ``text`` (code points).

    The two differ only after characters outside the basic plane, such as emoji, which
    Qt counts as two units and Python as one.
    """
    if not text or max(text) <= "\uffff":
        return qt_position
    prefix = text.encode("utf-16-le")[: qt_position * 2]
    return len(prefix.decode("utf-16-le", errors="ignore"))


def index_to_utf16(text: str, index: int) -> int:
    """The opposite of :func:`utf16_to_index`: a Python index as a Qt cursor position."""
    if not text or max(text) <= "\uffff":
        return index
    return len(text[:index].encode("utf-16-le")) // 2
