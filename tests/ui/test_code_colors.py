# SPDX-License-Identifier: GPL-3.0-only
"""Code colors must stay readable and apart from plain code in every shipped color scheme."""

from __future__ import annotations

import itertools
import math
import tomllib
from dataclasses import fields

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import QApplication

from mathix.editor.palette import EditorPalette
from mathix.editor.widgets.highlighter import MarkdownHighlighter
from mathix.ui.themes.presets import PRESETS, preset_text

# E-Ink has one color on purpose: there, bold and italic are what tell the roles apart.
_ONE_COLOR_SCHEMES = {"e-ink"}
_MIN_DISTANCE = 25  # "redmean" color difference; 0 = the same color
_PLAIN_ROLES = ("code_string", "code_number", "code_builtin")


def _distance(a: str, b: str) -> float:
    """Approximate perceived difference between two ``#rrggbb`` colors."""
    (r1, g1, b1), (r2, g2, b2) = (
        tuple(int(color[i : i + 2], 16) for i in (1, 3, 5)) for color in (a, b)
    )
    mean = (r1 + r2) / 2
    return math.sqrt(
        (2 + mean / 256) * (r1 - r2) ** 2
        + 4 * (g1 - g2) ** 2
        + (2 + (255 - mean) / 256) * (b1 - b2) ** 2
    )


def _palettes() -> list[tuple[str, EditorPalette]]:
    result = []
    for preset in PRESETS:
        data = tomllib.loads(preset_text(preset.id))
        for mode in ("dark", "light"):
            table = data[mode]["editor"]
            result.append(
                (
                    f"{preset.id}/{mode}",
                    EditorPalette(**{f.name: table[f.name] for f in fields(EditorPalette)}),
                )
            )
    return result


def _formats(palette: EditorPalette) -> dict[str, object]:
    QApplication.instance() or QApplication([])
    highlighter = MarkdownHighlighter(QTextDocument(), palette)
    return highlighter._formats


@pytest.mark.parametrize(("name", "palette"), _palettes(), ids=[n for n, _ in _palettes()])
def test_keywords_are_bold_and_comments_italic_in_every_scheme(
    name: str, palette: EditorPalette
) -> None:
    formats = _formats(palette)
    assert formats["code_keyword"].fontWeight() > 500, name  # type: ignore[attr-defined]
    assert formats["code_comment"].fontItalic(), name  # type: ignore[attr-defined]


@pytest.mark.parametrize(("name", "palette"), _palettes(), ids=[n for n, _ in _palettes()])
def test_strings_numbers_and_names_differ_from_plain_code_and_each_other(
    name: str, palette: EditorPalette
) -> None:
    if name.split("/", maxsplit=1)[0] in _ONE_COLOR_SCHEMES:
        pytest.skip("one-color scheme: the difference is bold and italic")
    formats = _formats(palette)
    colors = {role: formats[role].foreground().color().name() for role in _PLAIN_ROLES}  # type: ignore[attr-defined]
    colors["plain code"] = palette.code.lower()
    for (first, a), (second, b) in itertools.combinations(colors.items(), 2):
        assert _distance(a, b) >= _MIN_DISTANCE, f"{name}: {first} {a} vs {second} {b}"
