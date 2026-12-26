# SPDX-License-Identifier: GPL-3.0-only
"""Where the lines of the notebook paper go (no Qt).

With the grid off the editor draws a horizontal rule under every line of text, like a ruled
notebook, and goes on with rules of the last line's height below the end of the note.
A vertical margin line is drawn on the left in both paper modes.
"""

from __future__ import annotations

from collections.abc import Iterable

DOCUMENT_MARGIN = 30  # space around the text, in pixels; the margin line sits inside it
MARGIN_LINE_X = 14  # distance of the margin line from the left edge of the text area


def rule_positions(lines: Iterable[tuple[float, float]], pitch: float, limit: float) -> list[int]:
    """Y of every rule of the ruled paper.

    ``lines`` are the (top, bottom) of the visible text lines, in order; ``pitch`` is the height
    of an ordinary line and ``limit`` the bottom of the area to cover. A line that is about
    two (or three...) pitches tall, such as a title, gets that many evenly spaced rules, so the
    paper keeps the same rhythm. Below the last line the rules go on every ``pitch`` pixels.
    """
    rules: list[int] = []
    for top, bottom in lines:
        rows = max(1, round((bottom - top) / pitch)) if pitch >= 1 else 1
        rules.extend(round(top + (bottom - top) * i / rows) for i in range(1, rows + 1))
    if pitch >= 1:
        next_y = (rules[-1] if rules else 0) + pitch
        while next_y <= limit:
            rules.append(round(next_y))
            next_y += pitch
    return [y for y in rules if y <= limit]


def uniform_rules(anchor: float, pitch: float, top: float, bottom: float) -> list[int]:
    """Y of every rule of a real notebook: equally spaced, one every ``pitch`` pixels.

    ``anchor`` is where one rule falls (the bottom of the first line); the others follow it up
    and down the page. Only the rules between ``top`` and ``bottom`` are returned.
    """
    if pitch < 1:
        return []
    first = anchor + pitch * -((anchor - top) // pitch)  # the first rule at or below ``top``
    rules: list[int] = []
    y = first
    while y <= bottom:
        rules.append(round(y))
        y += pitch
    return rules
