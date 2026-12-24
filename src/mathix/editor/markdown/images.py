# SPDX-License-Identifier: GPL-3.0-only
"""Find a Markdown image, ``![alt](path)``, under the text cursor or the mouse pointer.

No Qt and no disk access: this only reads text. Which file the path means, and whether it may
be shown, is decided in ``mathix.core.attachments``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# ![alt](target) or ![alt](<target with spaces>), with an optional "title".
_IMAGE = re.compile(r"!\[(?P<alt>[^\]\n]*)\]\((?P<target><[^>\n]+>|[^)\s]+)(?:\s+\"[^\"\n]*\")?\)")
# Same rule as the highlighter's inline code (highlighting.py).
_INLINE_CODE = re.compile(r"`[^`\n]+`|(?<![\w'`])'(?![\s'])[^'\n]+?(?<!\s)'(?![\w'])")
_FENCE = re.compile(r"^\s*(```|~~~|''')")
_FENCED_BLOCK = re.compile(r"```.*?```|~~~.*?~~~|'''.*?'''", re.DOTALL)


@dataclass(frozen=True)
class ImageRef:
    """One image link: where it is in the text and what it points to."""

    start: int
    end: int  # exclusive
    alt: str
    target: str  # as written, without the optional <...>


def _in_code_block(text: str, line_start: int) -> bool:
    """True when the line starting at ``line_start`` is inside a fenced code block."""
    inside = False
    for line in text[:line_start].splitlines():
        if _FENCE.match(line):
            inside = not inside
    return inside


def _in_inline_code(line: str, column: int) -> bool:
    """True when ``column`` is inside a `code` or 'code' span of this line."""
    return any(match.start() < column < match.end() for match in _INLINE_CODE.finditer(line))


def find_all_images(text: str) -> list[ImageRef]:
    """Every image link of ``text`` that is not inside code, in order.

    Used by the read-only preview, which shows all images of a note at once.
    """
    masked = text
    for pattern in (_FENCED_BLOCK, _INLINE_CODE):
        masked = pattern.sub(lambda match: " " * len(match.group()), masked)
    refs: list[ImageRef] = []
    for match in _IMAGE.finditer(masked):
        original = _IMAGE.match(text, match.start())
        if original is None:  # cannot happen: the mask keeps every non-code character
            continue
        target = original.group("target")
        if target.startswith("<"):
            target = target[1:-1]
        refs.append(ImageRef(original.start(), original.end(), original.group("alt"), target))
    return refs


def find_image_at(text: str, index: int) -> ImageRef | None:
    """The image link that contains ``index`` (a character offset), or ``None``.

    The position just after the closing parenthesis counts as inside, like for formulas.
    Links inside code (fenced blocks and `inline code`) are not images.
    """
    if not 0 <= index <= len(text):
        return None
    line_start = text.rfind("\n", 0, index) + 1
    line_end = text.find("\n", index)
    if line_end == -1:
        line_end = len(text)
    line = text[line_start:line_end]
    for match in _IMAGE.finditer(line):
        if not match.start() <= index - line_start <= match.end():
            continue
        if _in_inline_code(line, match.start()) or _in_code_block(text, line_start):
            return None
        target = match.group("target")
        if target.startswith("<"):
            target = target[1:-1]
        return ImageRef(
            line_start + match.start(), line_start + match.end(), match.group("alt"), target
        )
    return None
