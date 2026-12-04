# SPDX-License-Identifier: GPL-3.0-only
"""Decide how Ctrl+B (bold) and Ctrl+I (italic) change the text.

Markdown uses asterisks: ``*italic*``, ``**bold**`` and ``***both***``. So the
only thing to know is how many ``*`` already touch the selection on each side.
This is plain arithmetic, with no Qt, so it is easy to test. The editor widget
counts the asterisks and applies the plan.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EmphasisPlan:
    """What to do around the selection.

    Attributes:
        remove: True to delete asterisks, False to add them.
        count: How many asterisks to add/remove on EACH side (1 italic, 2 bold).
    """

    remove: bool
    count: int


def plan_emphasis(stars_before: int, stars_after: int, *, bold: bool) -> EmphasisPlan:
    """Plan a bold/italic toggle.

    Args:
        stars_before: Consecutive ``*`` right before the selection.
        stars_after: Consecutive ``*`` right after the selection.
        bold: True for bold (``**``), False for italic (``*``).

    Both sides must carry the style for it to count as "already applied".
    One star means italic, two mean bold, three mean both.
    """
    around = min(stars_before, stars_after)
    if bold:
        already = around in (2, 3)
        return EmphasisPlan(remove=already, count=2)
    already = around in (1, 3)
    return EmphasisPlan(remove=already, count=1)
