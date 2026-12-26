# SPDX-License-Identifier: GPL-3.0-only
"""Prepare a note's text for the read-only preview (no Qt in this file).

The preview shows the note with Qt's own Markdown renderer. Qt cannot draw LaTeX or find
the pictures of a library by itself, so this module swaps every formula and every image link
for a placeholder picture address (``mathix-formula:3``, ``mathix-image:1``) and returns the
pictures separately. The note on disk is never touched: all of this works on a copy of the text.

What happens to each formula:
- a block formula (``$$...$$``) becomes a picture in its own paragraph;
- an inline formula (``$...$``) becomes a picture inside the line only when it is no taller
  than ``inline_max_height`` (a tall fraction or sum would push the lines apart); otherwise it
  stays as the text that was typed;
- a formula that cannot be drawn shows its source (a block as a code block).
"""

from __future__ import annotations

import re
import string
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from mathix.core.attachments import resolve_image_target
from mathix.editor.markdown.images import find_all_images
from mathix.i18n import tr
from mathix.math.latex.cursor import find_all_formulas
from mathix.math.rendering import FormulaRenderError, RenderedFormula

FORMULA_PREFIX = "mathix-formula:"
IMAGE_PREFIX = "mathix-image:"

# What draws a formula: LaTeX and True for a block formula, picture out (raises
# FormulaRenderError).
Drawer = Callable[[str, bool], RenderedFormula]


@dataclass(frozen=True)
class PreviewContent:
    """The Markdown to show plus the pictures its placeholders stand for."""

    markdown: str
    formulas: dict[str, RenderedFormula] = field(default_factory=dict)  # address -> picture
    block_formulas: frozenset[str] = frozenset()  # addresses that sit alone in a paragraph
    images: dict[str, Path] = field(default_factory=dict)  # address -> file in the library
    # address -> where that formula or image starts in the note's text (a Python index)
    positions: dict[str, int] = field(default_factory=dict)


def escape_markdown(text: str) -> str:
    """``text`` with every punctuation mark escaped, so Markdown shows it as it is typed."""
    return "".join("\\" + char if char in string.punctuation else char for char in text)


def _fenced(source: str) -> str:
    """``source`` inside a code fence longer than any run of backticks it contains."""
    longest = max((len(run) for run in re.findall(r"`+", source)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"\n\n{fence}\n{source}\n{fence}\n\n"


def _apostrophe_fences(text: str) -> list[tuple[int, int, str]]:
    """Edits that turn ``'''`` code fences into backtick fences, which Qt understands.

    The editor accepts ``'''python`` ... ``'''`` as a code block, but Qt's Markdown does not,
    so the preview shows the block with the usual fence. Fences of other kinds are skipped, so a
    ``'''`` line inside a backtick block is left alone.
    """
    edits: list[tuple[int, int, str]] = []
    closer: str | None = None
    offset = 0
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        indent = offset + len(line) - len(stripped)
        if closer is None:
            for fence in ("```", "~~~", "'''"):
                if stripped.startswith(fence):
                    closer = fence
                    if fence == "'''":
                        edits.append((indent, indent + 3, "```"))
                    break
        elif stripped.startswith(closer):
            if closer == "'''":
                edits.append((indent, indent + 3, "```"))
            closer = None
        offset += len(line)
    return edits


def build_preview(
    text: str,
    *,
    draw: Drawer,
    inline_max_height: int,
    note: Path | None,
    root: Path | None,
) -> PreviewContent:
    """Turn ``text`` into :class:`PreviewContent`.

    Args:
        text: the note, as typed (never changed).
        draw: draws one formula (text, is it a block); ``FormulaRenderError`` means "show the
            source".
        inline_max_height: tallest picture, in the units ``draw`` returns, that may sit in a
            line of text.
        note: the note's file, to find images next to it.
        root: the library folder; images outside it are never shown.
    """
    edits: list[tuple[int, int, str]] = _apostrophe_fences(text)
    images: dict[str, Path] = {}
    formulas: dict[str, RenderedFormula] = {}
    block_formulas: set[str] = set()
    positions: dict[str, int] = {}

    for image in find_all_images(text):
        path = resolve_image_target(image.target, note, root)
        if path is None:
            shown = image.alt or image.target
            edits.append((image.start, image.end, "*" + escape_markdown(_missing(shown)) + "*"))
            continue
        address = f"{IMAGE_PREFIX}{len(images)}"
        images[address] = path
        positions[address] = image.start
        alt = escape_markdown(image.alt) or "image"  # Qt drops an image with no alt text
        edits.append((image.start, image.end, f"![{alt}]({address})"))

    taken = [(start, end) for start, end, _ in edits]
    for span in find_all_formulas(text):
        if any(span.start < end and start < span.end for start, end in taken):
            continue  # a formula inside an image's text: leave it with the image
        original = text[span.start : span.end]
        try:
            picture = draw(span.latex, span.display)
        except FormulaRenderError:
            edits.append(
                (
                    span.start,
                    span.end,
                    _fenced(original) if span.display else escape_markdown(original),
                )
            )
            continue
        if not span.display and picture.height > inline_max_height:
            edits.append((span.start, span.end, escape_markdown(original)))
            continue
        address = f"{FORMULA_PREFIX}{len(formulas)}"
        formulas[address] = picture
        positions[address] = span.start
        if span.display:
            block_formulas.add(address)
            edits.append((span.start, span.end, f"\n\n![formula]({address})\n\n"))
        else:
            edits.append((span.start, span.end, f"![formula]({address})"))

    markdown = text
    for start, end, new in sorted(edits, reverse=True):
        markdown = markdown[:start] + new + markdown[end:]
    return PreviewContent(markdown, formulas, frozenset(block_formulas), images, positions)


def _missing(name: str) -> str:
    """The words shown where an image cannot be shown."""
    return tr("preview.image_missing", name=name)


_WORD = re.compile(r"\w+")


def locate_in_source(source: str, shown: str, offset: int, expected: float) -> int:
    """Where in the note's text the spot ``offset`` of the shown line comes from.

    The preview shows a paragraph without its Markdown marks, so the position cannot be
    copied; instead the word under the click is looked for in the note. When it occurs several
    times, the occurrence whose neighbours (the words before and after) are the same wins, and
    then the one nearest to where the reader is in the note (``expected``, 0.0 to 1.0).
    Returns an index into ``source``; with no word under the click, the start of the line
    that best fits ``expected``.
    """
    guess = int(min(max(expected, 0.0), 1.0) * len(source))
    shown_words = list(_WORD.finditer(shown))
    here = next((i for i, m in enumerate(shown_words) if m.start() <= offset <= m.end()), None)
    if here is None:
        return source.rfind("\n", 0, guess) + 1
    word = shown_words[here]
    before = shown_words[here - 1].group().lower() if here > 0 else ""
    after = shown_words[here + 1].group().lower() if here + 1 < len(shown_words) else ""
    found = list(_WORD.finditer(source))
    best: tuple[int, int, int] | None = None  # (neighbours matched, -distance, start)
    for index, match in enumerate(found):
        if match.group().lower() != word.group().lower():
            continue
        score = 0
        if before and index > 0 and found[index - 1].group().lower() == before:
            score += 1
        if after and index + 1 < len(found) and found[index + 1].group().lower() == after:
            score += 1
        candidate = (score, -abs(match.start() - guess), match.start())
        if best is None or candidate[:2] > best[:2]:
            best = candidate
    if best is None:
        return source.rfind("\n", 0, guess) + 1
    return best[2] + min(max(offset - word.start(), 0), len(word.group()))
