# SPDX-License-Identifier: GPL-3.0-only
"""The preview looks like the editor's page: paper lines, colored code, tidy tables."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QColor, QFont, QImage, QTextCursor
from PySide6.QtWidgets import QApplication

from mathix.editor.palette import palette_for
from mathix.ui.widgets.note_preview import NotePreview


def _preview(text: str, grid: bool = True) -> NotePreview:
    QApplication.instance() or QApplication([])
    view = NotePreview()
    view.resize(500, 400)
    view.apply_colors(palette_for("dark"))
    view.set_grid(grid)
    view.show_note(text, None, None)
    view.show()
    QApplication.processEvents()
    return view


def _colors_of(image: QImage) -> set[int]:
    return {image.pixel(x, y) for x in range(0, 200, 3) for y in range(0, 200, 3)}


def test_grid_and_rules_are_painted_and_differ() -> None:
    palette = palette_for("dark")
    grid = _preview("", grid=True)
    ruled = _preview("", grid=False)
    grid_image = grid.viewport().grab().toImage()
    ruled_image = ruled.viewport().grab().toImage()
    assert QColor(palette.grid).rgb() in _colors_of(grid_image)
    assert QColor(palette.rule).rgb() in _colors_of(ruled_image)
    assert QColor(palette.margin).rgb() in {grid_image.pixel(14, y) for y in range(0, 100)}


def test_python_block_is_colored_and_fixed_width() -> None:
    view = _preview("```python\ndef f():\n    return 1\n```\n")
    cursor = QTextCursor(view.document())
    cursor.setPosition(1)  # inside the word "def"
    cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor)
    fmt = cursor.charFormat()
    assert fmt.fontWeight() == QFont.Weight.Bold
    assert fmt.foreground().color().name() == palette_for("dark").link.lower()


def test_table_after_code_has_no_extra_empty_line() -> None:
    view = _preview("```\nx\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n")
    hidden = []
    block = view.document().begin()
    while block.isValid():
        if not block.isVisible():
            hidden.append(block.text())
        block = block.next()
    assert hidden == [""]


def test_tall_inline_formula_is_drawn_too() -> None:
    view = _preview(r"Root $x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}$ here")
    assert "\\frac" not in view.toPlainText()


def test_every_line_of_the_preview_sits_on_a_row_of_the_paper() -> None:
    view = _preview("# Title\n\nfirst line\n\n- one\n- two\n\n```\ncode\n```\n\nlast\n", grid=False)
    pitch = view._row_height()
    layout = view.document().documentLayout()
    block = view.document().begin()
    tops = []
    while block.isValid():
        tops.append(layout.blockBoundingRect(block).top() - 28)  # 28: the page margin
        block = block.next()
    assert all(abs(top % pitch) < 0.6 or abs(top % pitch - pitch) < 0.6 for top in tops), tops


def test_a_tall_picture_is_padded_to_whole_rows() -> None:
    view = _preview("before\n\n$$x = \\frac{-b}{2a}$$\n\nafter\n", grid=False)
    pitch = view._row_height()
    layout = view.document().documentLayout()
    last = view.document().lastBlock()
    top = layout.blockBoundingRect(last).top() - 28
    assert abs(top % pitch) < 0.6 or abs(top % pitch - pitch) < 0.6


def test_a_table_after_a_code_block_keeps_its_top_border_visible() -> None:
    view = _preview("```\ncode\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n", grid=False)
    pitch = view._row_height()
    code = view.document().begin()
    assert code.blockFormat().bottomMargin() == 0  # its shading must not cover the table
    layout = view.document().documentLayout()
    cell = code.next()
    while not cell.isVisible():
        cell = cell.next()
    gap = layout.blockBoundingRect(cell).top() - (
        layout.blockBoundingRect(code).top() + code.layout().lineAt(0).height()
    )
    assert gap >= pitch / 2
