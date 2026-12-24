# SPDX-License-Identifier: GPL-3.0-only
"""A short reference of the Markdown syntax, shown in the Settings window (no Qt).

Each entry carries a one-line ``example`` and the ``style`` Mathix should give it
while typing. A unit test runs every example through the real highlighter, so this
reference can never promise a color or style the editor does not actually produce.
Entries with ``style=None`` are standard Markdown that other programs understand
but that Mathix does not style (or display) yet.

The words (names, notes, section titles) are not here: they live in the translation
files under the keys ``cheat.<id>.name`` / ``cheat.<id>.note`` / ``cheat.section.<id>``.
What is typed (``syntax``) is the same in every language.
"""

from __future__ import annotations

from dataclasses import dataclass

from mathix.i18n import tr


@dataclass(frozen=True, slots=True)
class CheatEntry:
    """One thing the user can write."""

    id: str  # key prefix in the translation files
    syntax: str  # what to type (may span lines)
    example: str = ""  # one line used by the tests (defaults to ``syntax``)
    style: str | None = None  # style name the highlighter must give ``example``
    has_note: bool = True  # False when the entry has no tip to show

    @property
    def name(self) -> str:
        """What it is, in plain words, in the current language."""
        return tr(f"cheat.{self.id}.name")

    @property
    def note(self) -> str:
        """A tip, a shortcut, or a limitation, in the current language."""
        return tr(f"cheat.{self.id}.note") if self.has_note else ""

    @property
    def sample(self) -> str:
        """The line the tests feed to the highlighter."""
        return self.example or self.syntax


@dataclass(frozen=True, slots=True)
class CheatSection:
    """A titled group of entries."""

    id: str
    entries: tuple[CheatEntry, ...]

    @property
    def title(self) -> str:
        return tr(f"cheat.section.{self.id}")


def intro() -> str:
    """The sentence above the reference, in the current language."""
    return tr("cheat.intro")


CHEAT_SHEET: tuple[CheatSection, ...] = (
    CheatSection(
        "text",
        (
            CheatEntry("bold", "**text**", style="bold"),
            CheatEntry("italic", "*text*", style="italic"),
            CheatEntry("bold_italic", "***text***", style="bold_italic"),
            CheatEntry("strike", "~~text~~", style="strike", has_note=False),
            CheatEntry("code_inline", "`code`", style="code_inline"),
        ),
    ),
    CheatSection(
        "headings",
        (CheatEntry("heading", "# Title", style="h1"),),
    ),
    CheatSection(
        "lists",
        (
            CheatEntry("bullets", "- item", style="list_marker"),
            CheatEntry("numbered", "1. item", style="list_marker"),
            CheatEntry("todo", "- [ ] task\n- [x] done", example="- [ ] task", style="task_box"),
        ),
    ),
    CheatSection(
        "quotes_code",
        (
            CheatEntry("quote", "> quoted text", style="quote", has_note=False),
            CheatEntry("code_block", "```\ncode\n```", example="```", style="code_block"),
        ),
    ),
    CheatSection(
        "links",
        (
            CheatEntry("web_link", "[text](https://site.com)", style="external_link"),
            CheatEntry("note_link", "[[Note name]]", style="link"),
            CheatEntry("image", "![description](picture.png)", style="image"),
        ),
    ),
    CheatSection(
        "math",
        (
            CheatEntry("formula_inline", "$x^2 + 1$", style="math_inline"),
            CheatEntry("formula_block", "$$x = \\frac{-b}{2a}$$", style="math_inline"),
            CheatEntry("formula_parts", "\\frac{a}{b}  \\sqrt{x}  x^2  x_1  \\alpha"),
            CheatEntry(
                "formula_matrix",
                "$$\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}$$",
                style="math_inline",
            ),
            CheatEntry(
                "formula_cases",
                "$$f(x)=\\begin{cases} x & x>0 \\\\ 0 & x\\le 0 \\end{cases}$$",
                style="math_inline",
            ),
        ),
    ),
    CheatSection(
        "shortcuts",
        (
            CheatEntry("new_note", "Ctrl+N"),
            CheatEntry("save", "Ctrl+S"),
            CheatEntry("sidebar", "Ctrl+\\"),
            CheatEntry("show_formula", "Ctrl+Enter"),
            CheatEntry("preview", "Ctrl+E"),
            CheatEntry("rename", "F2"),
            CheatEntry("trash", "Del"),
        ),
    ),
    CheatSection(
        "other",
        (
            CheatEntry("hr", "---", style="hr"),
            CheatEntry(
                "table", "| a | b |\n|---|---|\n| 1 | 2 |", example="| a | b |", style="table_bar"
            ),
        ),
    ),
)
