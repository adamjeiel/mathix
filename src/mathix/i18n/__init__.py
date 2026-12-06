# SPDX-License-Identifier: GPL-3.0-only
"""Every text the user reads, in the language the user chose.

How it works (docs/development/translations.md):
- Texts live in one JSON file per language, ``locales/<code>.json``, never in the code.
- The code asks for a text by a stable key: ``tr("sidebar.open_library")``.
- English (``en.json``) is the reference: a key missing from another language falls back
  to English, and a key missing everywhere shows the key itself, so a gap is easy to see.
- The language is chosen once, when the program starts (Settings > General), so no widget
  has to re-translate itself while it is open.

This package uses only the standard library, so every layer may import it.
"""

from mathix.i18n.catalog import (
    DEFAULT_LANGUAGE,
    LANGUAGE_NAMES,
    LANGUAGES,
    SYSTEM_LANGUAGE,
    current_language,
    detect_system_language,
    resolve_language,
    set_language,
    tr,
    tr_plural,
    tr_symbol,
)

__all__ = [
    "DEFAULT_LANGUAGE",
    "LANGUAGES",
    "LANGUAGE_NAMES",
    "SYSTEM_LANGUAGE",
    "current_language",
    "detect_system_language",
    "resolve_language",
    "set_language",
    "tr",
    "tr_plural",
    "tr_symbol",
]
