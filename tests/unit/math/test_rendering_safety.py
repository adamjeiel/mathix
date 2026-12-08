# SPDX-License-Identifier: GPL-3.0-only
"""The renderer must not be tricked into huge images or into running TeX (audit 4.1, 4.2)."""

from __future__ import annotations

import pytest

pytest.importorskip("matplotlib")

import matplotlib
from matplotlib.figure import Figure

from mathix.math.rendering import FormulaRenderError, clear_cache, render
from mathix.math.rendering import renderer as renderer_module


@pytest.fixture(autouse=True)
def _fresh_cache() -> None:
    clear_cache()


def test_4_1_usetex_is_always_off_in_the_renderer_settings() -> None:
    assert renderer_module._MATHTEXT_SETTINGS["text.usetex"] is False


def test_4_1_a_user_matplotlibrc_with_usetex_does_not_change_the_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[bool] = []
    real_figure_text = Figure.text

    def spy(self: object, *args: object, **kwargs: object) -> object:
        seen.append(bool(matplotlib.rcParams["text.usetex"]))
        return real_figure_text(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Figure, "text", spy)
    with matplotlib.rc_context({"text.usetex": True}):  # what MATPLOTLIBRC could set
        result = render(r"\frac{a}{b}")
    assert result.png.startswith(b"\x89PNG")
    assert seen
    assert not any(seen)


def test_4_2_a_huge_horizontal_space_is_refused() -> None:
    with pytest.raises(FormulaRenderError):
        render(r"\hspace{100000}x")


def test_4_2_a_huge_vertical_stack_is_refused() -> None:
    with pytest.raises(FormulaRenderError):
        render(r"\begin{matrix}" + r"x\\" * 600 + r"x\end{matrix}")


def test_4_2_the_limit_scales_with_dpi() -> None:
    # Nothing a person would write gets near the limit, at any screen density.
    wide = render(r"a+b+c+d+e+f+g+h+i+j+k+l+m+n+o+p", font_size=16, dpi=192)
    assert wide.width < 4096 * 2


def test_4_2_normal_formulas_still_work() -> None:
    assert render(r"\frac{-b\pm\sqrt{b^2-4ac}}{2a}").width > 20
