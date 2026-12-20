# SPDX-License-Identifier: GPL-3.0-only
"""Tidy Markdown tables: make every column the same width in the text (no Qt).

The editor calls ``format_table`` only when the user asks for it (a shortcut); a note is never
rewritten by itself. The work is done on plain lines of text so it is covered by ordinary unit
tests. Rules that keep the user's text safe:

* A ``|`` inside inline code (`` `a|b` ``) or inside a formula (``$|x|$``) is part of the cell,
  not a column border, exactly like the editor's colors treat it. ``\\|`` is never a border.
* No cell text is ever dropped or reworded: only the spaces around the cells change.
* Formatting a table that is already tidy gives back the same text.
"""

from __future__ import annotations

import re
import unicodedata

# The same patterns the highlighter uses, so a bar is a border here only where it is colored
# as a border there.
from mathix.editor.markdown.highlighting import _CODE, _MATH_DISPLAY, _MATH_INLINE

_DELIMITER_CELL = re.compile(r"^:?-+:?$")
MIN_COLUMN_WIDTH = 3  # "---" is the shortest delimiter Markdown accepts


def _protected(text: str) -> list[bool]:
    """For every character: True when it is inside inline code or a formula."""
    flags = [False] * len(text)
    without_code = _CODE.sub(lambda match: " " * len(match.group()), text)
    for pattern, source in (
        (_CODE, text),
        (_MATH_DISPLAY, without_code),
        (_MATH_INLINE, without_code),
    ):
        for match in pattern.finditer(source):
            for index in range(match.start(), match.end()):
                flags[index] = True
    return flags


def _border_positions(text: str) -> list[int]:
    """Where the column borders (``|``) of a line are."""
    protected = _protected(text)
    borders = []
    for index, char in enumerate(text):
        if char != "|" or protected[index]:
            continue
        backslashes = 0
        while index - backslashes - 1 >= 0 and text[index - backslashes - 1] == "\\":
            backslashes += 1
        if backslashes % 2 == 0:  # an odd number of backslashes escapes the bar
            borders.append(index)
    return borders


def is_row_line(text: str) -> bool:
    """True if the line looks like a row of a table (it has a column border)."""
    return bool(_border_positions(text))


def split_row(text: str) -> list[str]:
    """The cells of one row, trimmed, without the outer bars."""
    borders = _border_positions(text)
    edges = [-1, *borders, len(text)]
    cells = [text[edges[i] + 1 : edges[i + 1]].strip() for i in range(len(edges) - 1)]
    stripped = text.strip()
    # "| a | b |" gives an empty piece before the first and after the last bar: not cells.
    if cells and not cells[0] and stripped.startswith("|"):
        cells = cells[1:]
    if cells and not cells[-1] and stripped.endswith("|") and len(cells) > 1:
        cells = cells[:-1]
    return cells


def is_delimiter_row(text: str) -> bool:
    """True for the ``|---|:--:|`` row that separates the header from the body."""
    cells = split_row(text)
    return bool(cells) and all(_DELIMITER_CELL.match(cell) for cell in cells)


def _alignment(cell: str) -> str:
    """``left``, ``right``, ``center`` or ``none`` from a delimiter cell like ``:--:``."""
    start, end = cell.startswith(":"), cell.endswith(":")
    if start and end:
        return "center"
    if end:
        return "right"
    return "left" if start else "none"


def display_width(text: str) -> int:
    """How many columns of a fixed-width font the text takes (wide characters take two)."""
    width = 0
    for char in text:
        if unicodedata.combining(char):
            continue
        width += 2 if unicodedata.east_asian_width(char) in "WF" else 1
    return width


def find_table(
    lines: list[str], index: int, blocked: list[bool] | None = None
) -> tuple[int, int] | None:
    """The table that contains ``lines[index]`` as ``(first, last)`` line numbers, or None.

    ``lines`` are consecutive lines of a note. A table is a header row, then a delimiter row
    with the same number of cells, then any number of rows. ``blocked`` marks lines that can
    not be part of a table (the inside of a code block, for instance).
    """
    blocked = blocked or [False] * len(lines)
    if not 0 <= index < len(lines) or blocked[index] or not is_row_line(lines[index]):
        return None
    # The run of row-like lines around the cursor line.
    first = index
    while first > 0 and not blocked[first - 1] and is_row_line(lines[first - 1]):
        first -= 1
    last = index
    while last + 1 < len(lines) and not blocked[last + 1] and is_row_line(lines[last + 1]):
        last += 1
    # The first header + delimiter pair inside that run decides where the table starts.
    for start in range(first, last):
        header, delimiter = lines[start], lines[start + 1]
        if is_delimiter_row(delimiter) and len(split_row(header)) == len(split_row(delimiter)):
            return (start, last) if start <= index else None
    return None


def _pad(cell: str, width: int, alignment: str) -> str:
    gap = width - display_width(cell)
    if alignment == "right":
        return " " * gap + cell
    if alignment == "center":
        return " " * (gap // 2) + cell + " " * (gap - gap // 2)
    return cell + " " * gap


def _delimiter(width: int, alignment: str) -> str:
    if alignment == "center":
        return ":" + "-" * (width - 2) + ":"
    if alignment == "right":
        return "-" * (width - 1) + ":"
    if alignment == "left":
        return ":" + "-" * (width - 1)
    return "-" * width


def format_table(lines: list[str]) -> list[str]:
    """The same table with every column as wide as its widest cell.

    ``lines`` is the whole table: header, delimiter row, body rows. The alignment marks of the
    delimiter row (``:---``, ``:-:``, ``---:``) are kept and also decide how cells are padded.
    A row with fewer cells than the header gets empty cells; a row with more makes the table
    wider (no text is lost). The indentation of the first line is given to every line.
    Cells are padded like their column is aligned (the header too).
    """
    indent = lines[0][: len(lines[0]) - len(lines[0].lstrip())]
    rows = [split_row(line) for line in lines]
    columns = max(len(row) for row in rows)
    rows = [row + [""] * (columns - len(row)) for row in rows]
    alignments = [_alignment(cell) if cell else "none" for cell in rows[1]]
    widths = [
        max(MIN_COLUMN_WIDTH, *(display_width(row[col]) for i, row in enumerate(rows) if i != 1))
        for col in range(columns)
    ]
    formatted = []
    for number, row in enumerate(rows):
        if number == 1:
            cells = [_delimiter(widths[col], alignments[col]) for col in range(columns)]
        else:
            cells = [_pad(row[col], widths[col], alignments[col]) for col in range(columns)]
        formatted.append(f"{indent}| " + " | ".join(cells) + " |")
    return formatted
