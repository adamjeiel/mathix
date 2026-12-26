# SPDX-License-Identifier: GPL-3.0-only
"""The preview text swaps formulas and images for placeholders without touching the note."""

from __future__ import annotations

from pathlib import Path

from mathix.editor.markdown.images import find_all_images
from mathix.math.latex.cursor import find_all_formulas
from mathix.math.rendering import FormulaRenderError, RenderedFormula
from mathix.ui.widgets.preview_content import build_preview


def _draw(height: int = 10):  # type: ignore[no-untyped-def]
    def draw(latex: str, display: bool) -> RenderedFormula:
        if "bad" in latex:
            raise FormulaRenderError("bad")
        return RenderedFormula(b"png", 20, height)

    return draw


def _build(text: str, height: int = 10, root: Path | None = None):  # type: ignore[no-untyped-def]
    return build_preview(text, draw=_draw(height), inline_max_height=20, note=None, root=root)


def test_find_all_formulas_ignores_code() -> None:
    spans = find_all_formulas("$a$ and `$b$` and\n```\n$c$\n```\n$$d$$")
    assert [s.latex for s in spans] == ["a", "d"]
    assert [s.display for s in spans] == [False, True]


def test_find_all_images_ignores_code() -> None:
    text = "![a](x.png) `![b](y.png)`\n```\n![c](z.png)\n```"
    assert [i.target for i in find_all_images(text)] == ["x.png"]


def test_inline_formula_becomes_a_picture() -> None:
    content = _build("so $x^2$ here")
    assert "![formula](mathix-formula:0)" in content.markdown
    assert not content.block_formulas


def test_block_formula_sits_alone() -> None:
    content = _build("$$x$$")
    assert "mathix-formula:0" in content.block_formulas
    assert "\n\n![formula](mathix-formula:0)\n\n" in content.markdown


def test_tall_inline_formula_stays_as_text() -> None:
    content = _build(r"$\sum x$", height=50)
    assert not content.formulas
    assert "$" in content.markdown


def test_tall_block_formula_is_still_drawn() -> None:
    assert _build("$$x$$", height=50).formulas


def test_failed_block_shows_its_source() -> None:
    content = _build("$$bad$$")
    assert not content.formulas
    assert "```\n$$bad$$\n```" in content.markdown


def test_failed_inline_shows_its_source() -> None:
    content = _build("a $bad$ b")
    assert not content.formulas
    assert "bad" in content.markdown


def test_prices_are_not_formulas() -> None:
    assert _build("costs $5 and $6").markdown.count("mathix-formula") == 0


def test_formula_in_code_block_is_left_alone() -> None:
    text = "```\n$x$\n```"
    assert _build(text).markdown == text


def test_missing_image_shows_its_name(tmp_path: Path) -> None:
    content = _build("![pic](nope.png)", root=tmp_path)
    assert not content.images
    assert "mathix-image" not in content.markdown
    assert content.markdown.startswith("*")


def test_apostrophe_fence_becomes_a_backtick_fence() -> None:
    content = _build("'''python\nprint(1)\n'''\n\n$x$")
    assert content.markdown.startswith("```python\nprint(1)\n```")
    assert "mathix-formula:0" in content.markdown


def test_apostrophes_inside_a_backtick_block_are_left_alone() -> None:
    text = "```\n'''\nnot a fence\n'''\n```"
    assert _build(text).markdown == text


def test_locate_finds_the_word_under_the_click() -> None:
    from mathix.ui.widgets.preview_content import locate_in_source

    source = "# Title\n\nSome **bold** words here.\n"
    shown = "Some bold words here."
    index = locate_in_source(source, shown, shown.index("words") + 2, 0.5)
    assert source[index - 2 : index + 3] == "words"


def test_locate_picks_the_occurrence_with_the_same_neighbours() -> None:
    from mathix.ui.widgets.preview_content import locate_in_source

    source = "the cat sat\n\nthe dog ran\n\nthe end\n"
    shown = "the dog ran"
    index = locate_in_source(source, shown, shown.index("dog"), 0.0)
    assert source[index : index + 3] == "dog"


def test_locate_without_a_word_goes_to_a_line_start() -> None:
    from mathix.ui.widgets.preview_content import locate_in_source

    source = "one\ntwo\nthree\n"
    index = locate_in_source(source, "  ", 1, 0.5)
    assert index == 0 or source[index - 1] == "\n"


def test_formulas_remember_where_they_start() -> None:
    content = _build("ab $x$ cd")
    assert content.positions["mathix-formula:0"] == 3


def test_image_without_alt_text_still_gets_a_placeholder(tmp_path: Path) -> None:
    (tmp_path / "pic.png").write_bytes(b"x")
    content = build_preview(
        "![](pic.png)", draw=_draw(), inline_max_height=20, note=tmp_path / "n.md", root=tmp_path
    )
    assert content.markdown == "![image](mathix-image:0)"
