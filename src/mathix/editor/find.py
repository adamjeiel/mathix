# SPDX-License-Identifier: GPL-3.0-only
"""Counting matches for the find bar (no Qt)."""

from __future__ import annotations


def count_matches(text: str, query: str) -> int:
    """How many times ``query`` appears in ``text``, ignoring case; 0 for an empty query."""
    if not query:
        return 0
    return text.casefold().count(query.casefold())
