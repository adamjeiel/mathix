# SPDX-License-Identifier: GPL-3.0-only
"""A short reference of the Markdown syntax, shown in the Settings window (no Qt).

Each entry carries a one-line ``example`` and the ``style`` Mathix should give it
while typing. A unit test runs every example through the real highlighter, so this
reference can never promise a color or style the editor does not actually produce.
Entries with ``style=None`` are standard Markdown that other programs understand
but that Mathix does not style (or display) yet.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CheatEntry:
    """One thing the user can write."""

    name: str  # what it is, in plain words
    syntax: str  # what to type (may span lines)
    note: str = ""  # a tip, a shortcut, or a limitation
    example: str = ""  # one line used by the tests (defaults to ``syntax``)
    style: str | None = None  # style name the highlighter must give ``example``

    @property
    def sample(self) -> str:
        """The line the tests feed to the highlighter."""
        return self.example or self.syntax


@dataclass(frozen=True, slots=True)
class CheatSection:
    """A titled group of entries."""

    title: str
    entries: tuple[CheatEntry, ...]


INTRO = (
    "Your notes are plain Markdown files, so any program can open them. "
    "Mathix colors what it understands while you type."
)

CHEAT_SHEET: tuple[CheatSection, ...] = (
    CheatSection(
        "Text",
        (
            CheatEntry("Bold", "**text**", "Select text and press Ctrl+B.", style="bold"),
            CheatEntry("Italic", "*text*", "Select text and press Ctrl+I.", style="italic"),
            CheatEntry(
                "Bold and italic",
                "***text***",
                "Three asterisks on each side.",
                style="bold_italic",
            ),
            CheatEntry("Strikethrough", "~~text~~", "", style="strike"),
            CheatEntry(
                "Inline code", "`code`", "Backticks, for short snippets.", style="code_inline"
            ),
        ),
    ),
    CheatSection(
        "Headings",
        (
            CheatEntry(
                "Heading",
                "# Title",
                "From # (largest) to ###### (smallest). Always leave a space after the #.",
                style="h1",
            ),
        ),
    ),
    CheatSection(
        "Lists",
        (
            CheatEntry(
                "Bulleted list",
                "- item",
                "Also works with * or +. Always leave a space after the symbol. "
                "The symbol is shown in orange.",
                style="list_marker",
            ),
            CheatEntry(
                "Numbered list",
                "1. item",
                "A number, a dot and a space.",
                style="list_marker",
            ),
            CheatEntry(
                "To-do list",
                "- [ ] task\n- [x] done",
                "The dash is colored; the box is not drawn yet.",
                example="- [ ] task",
            ),
        ),
    ),
    CheatSection(
        "Quotes and code",
        (
            CheatEntry("Quote", "> quoted text", "", style="quote"),
            CheatEntry(
                "Code block",
                "```\ncode\n```",
                "Three backticks on their own line, before and after.",
                example="```",
                style="code_block",
            ),
        ),
    ),
    CheatSection(
        "Links",
        (
            CheatEntry(
                "Web link",
                "[text](https://site.com)",
                "Bold works inside the text: [**text**](https://site.com).",
                style="external_link",
            ),
            CheatEntry(
                "Link to a note",
                "[[Note name]]",
                "Colored now; jumping to the note comes in a later version.",
                style="link",
            ),
            CheatEntry("Image", "![description](picture.png)", "Not displayed yet."),
        ),
    ),
    CheatSection(
        "Math",
        (
            CheatEntry(
                "Formula in a line",
                "$x^2 + 1$",
                "Dollar signs with no space inside. Shown as colored text for now; "
                "drawing it as a formula comes later.",
                style="math_inline",
            ),
            CheatEntry(
                "Formula on its own",
                "$$x = \\frac{-b}{2a}$$",
                "Two dollar signs on each side.",
                style="math_inline",
            ),
        ),
    ),
    CheatSection(
        "Other",
        (
            CheatEntry("Horizontal line", "---", "On its own line. Not styled yet."),
            CheatEntry("Table", "| a | b |\n|---|---|\n| 1 | 2 |", "Not styled yet."),
        ),
    ),
)
