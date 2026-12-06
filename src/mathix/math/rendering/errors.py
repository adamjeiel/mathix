# SPDX-License-Identifier: GPL-3.0-only
"""The one error the formula renderer raises."""

from __future__ import annotations


class FormulaRenderError(Exception):
    """A formula could not be drawn (unknown command, unbalanced braces, too long...).

    The caller is expected to show the raw LaTeX text instead of the picture; this is
    never something to show to the user as an error dialog (docs/decisions/0002).
    """
