# SPDX-License-Identifier: GPL-3.0-only
"""Read the note given on the command line (``mathix note.md``), without Qt."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

MARKDOWN_SUFFIXES = (".md", ".markdown")


def note_argument(args: Sequence[str]) -> Path | None:
    """The first argument after the program name that is an existing Markdown file.

    Options (``-x``, ``--x``) and anything that is not a Markdown file are ignored, so a
    stray argument from a file manager can never stop Mathix from starting.
    """
    for argument in list(args)[1:]:
        if argument.startswith("-"):
            continue
        path = Path(argument).expanduser()
        if path.suffix.lower() in MARKDOWN_SUFFIXES and path.is_file():
            return path.resolve()
    return None
