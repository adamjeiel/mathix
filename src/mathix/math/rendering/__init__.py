# SPDX-License-Identifier: GPL-3.0-only
"""Drawing formulas as images (docs/decisions/0002-latex-rendering-engine.md).

The rest of the app uses only :func:`render`, :class:`RenderedFormula` and
:class:`FormulaRenderError`. What sits behind them (today matplotlib's mathtext)
can be replaced without touching anything else.
"""

from mathix.math.rendering.errors import FormulaRenderError
from mathix.math.rendering.renderer import RenderedFormula, clear_cache, render

__all__ = ["FormulaRenderError", "RenderedFormula", "clear_cache", "render"]
