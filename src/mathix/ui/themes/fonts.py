# SPDX-License-Identifier: GPL-3.0-only
"""The serif font used for titles (the editor's headings, panel titles, Settings pages).

Normal text stays in Helvetica. Titles use a serif face: Source Serif 4 when it is available
(a copy in ``ui/resources/fonts`` is loaded at start-up, see the README there), otherwise the
first serif on the preference list that the system has, otherwise the generic ``serif``.
"""

from __future__ import annotations

from collections.abc import Iterable

GENERIC_SERIF = "serif"

# Best first. All of these draw Greek letters, which Mathix uses a lot.
SERIF_PREFERENCE = (
    "Source Serif 4",
    "Source Serif Pro",
    "Source Serif",
    "Noto Serif",
    "DejaVu Serif",
    "Liberation Serif",
    "Georgia",
    "Times New Roman",
)


def pick_serif(available: Iterable[str], preference: Iterable[str] = SERIF_PREFERENCE) -> str:
    """The first family of ``preference`` that is in ``available`` (case does not matter)."""
    installed = {name.casefold(): name for name in available}
    for wanted in preference:
        found = installed.get(wanted.casefold())
        if found is not None:
            return found
    return GENERIC_SERIF


def load_serif_family(preference: Iterable[str] = ()) -> str:
    """Register the fonts shipped with Mathix and return the serif family to use.

    Needs the ``QApplication`` to exist. A missing or broken font file is not an error: the
    next family on the preference list is used.
    """
    from importlib import resources  # noqa: PLC0415 - the module itself must work without Qt

    from PySide6.QtGui import QFontDatabase  # noqa: PLC0415

    folder = resources.files("mathix.ui.resources").joinpath("fonts")
    if folder.is_dir():
        for entry in folder.iterdir():
            if entry.name.lower().endswith((".ttf", ".otf")):
                QFontDatabase.addApplicationFont(str(entry))
    return pick_serif(QFontDatabase.families(), tuple(preference) or SERIF_PREFERENCE)


def current_serif_family(preference: Iterable[str] = ()) -> str:
    """The serif family to use now, without registering the font files again."""
    from PySide6.QtGui import QFontDatabase  # noqa: PLC0415

    return pick_serif(QFontDatabase.families(), tuple(preference) or SERIF_PREFERENCE)
