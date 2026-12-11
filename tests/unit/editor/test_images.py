# SPDX-License-Identifier: GPL-3.0-only
"""Finding ``![alt](path)`` under the cursor (no Qt)."""

from __future__ import annotations

import pytest

from mathix.editor.markdown.images import find_image_at

LINE = "antes ![grafico](Anexos/g.png) depois"
START = LINE.index("!")
END = LINE.index(")") + 1


@pytest.mark.parametrize("index", [START, START + 5, END - 1, END])
def test_inside_and_just_after_the_link_finds_it(index: int) -> None:
    found = find_image_at(LINE, index)
    assert found is not None
    assert (found.start, found.end) == (START, END)
    assert found.alt == "grafico"
    assert found.target == "Anexos/g.png"


@pytest.mark.parametrize("index", [0, START - 1, END + 1, len(LINE)])
def test_outside_the_link_finds_nothing(index: int) -> None:
    assert find_image_at(LINE, index) is None


def test_angle_brackets_allow_spaces_and_are_removed() -> None:
    text = "![](<Anexos/minha foto.png>)"
    found = find_image_at(text, 3)
    assert found is not None
    assert found.target == "Anexos/minha foto.png"


def test_a_title_after_the_path_is_ignored() -> None:
    found = find_image_at('![a](x.png "um titulo")', 2)
    assert found is not None
    assert found.target == "x.png"


def test_a_plain_link_is_not_an_image() -> None:
    assert find_image_at("[texto](x.png)", 3) is None


def test_second_line_offsets_are_right() -> None:
    text = "primeira\n![](a.png)\nultima"
    start = text.index("!")
    found = find_image_at(text, start + 3)
    assert found is not None
    assert (found.start, found.end) == (start, start + len("![](a.png)"))


def test_images_in_code_are_not_images() -> None:
    assert find_image_at("`![](a.png)`", 5) is None
    assert find_image_at("```\n![](a.png)\n```", 6) is None
    assert find_image_at("```\ncodigo\n```\n![](a.png)", 20) is not None


def test_positions_out_of_range_find_nothing() -> None:
    assert find_image_at("![](a.png)", -1) is None
    assert find_image_at("![](a.png)", 99) is None


def test_images_inside_apostrophe_code_are_not_images() -> None:
    assert find_image_at("'![](a.png)'", 5) is None
    assert find_image_at("'''\n![](a.png)\n'''", 6) is None
    assert find_image_at("![](a.png) 'x'", 3) is not None
