# SPDX-License-Identifier: GPL-3.0-only
"""Loading the language files and looking texts up (no Qt, standard library only)."""

from __future__ import annotations

import json
import os
import re
from functools import cache
from importlib import resources

DEFAULT_LANGUAGE = "en"
SYSTEM_LANGUAGE = "system"  # the Settings value that means "follow the operating system"

# Language codes, in the order the Settings window lists them.
LANGUAGES = ("en", "pt_BR", "es", "de")

# Each language is shown by its own name, so a person can always find theirs.
LANGUAGE_NAMES = {
    "en": "English",
    "pt_BR": "Português (Brasil)",
    "es": "Español",
    "de": "Deutsch",
}

_current = DEFAULT_LANGUAGE


@cache
def load_catalog(code: str) -> dict[str, str]:
    """All texts of one language, ``{key: text}``. A missing or broken file gives ``{}``."""
    path = resources.files("mathix.i18n").joinpath("locales", f"{code}.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(key): str(text) for key, text in data.items()} if isinstance(data, dict) else {}


def set_language(code: str) -> str:
    """Use ``code`` for every later :func:`tr`. Unknown codes fall back to English.

    Returns the code that is now in use.
    """
    global _current  # noqa: PLW0603 - one language per running program, set once at start
    _current = code if code in LANGUAGES else DEFAULT_LANGUAGE
    return _current


def current_language() -> str:
    """The code of the language in use."""
    return _current


def tr(key: str, **fields: object) -> str:
    """The text for ``key`` in the current language, with ``{name}`` fields filled in."""
    text = load_catalog(_current).get(key)
    if text is None:
        text = load_catalog(DEFAULT_LANGUAGE).get(key, key)
    return text.format(**fields) if fields else text


def tr_plural(key: str, count: int, **fields: object) -> str:
    """``key.one`` when ``count`` is 1, otherwise ``key.other``; ``{count}`` is filled in."""
    suffix = "one" if count == 1 else "other"
    return tr(f"{key}.{suffix}", count=count, **fields)


def tr_symbol(name: str) -> str:
    """The translated name of a math symbol; its English name if there is no translation."""
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    key = f"symbol.{slug}"
    translated = tr(key)
    return name if translated == key else translated


def detect_system_language(environ: dict[str, str] | None = None) -> str:
    """The supported language that matches the operating system's, or English."""
    env = os.environ if environ is None else environ
    for variable in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        for part in env.get(variable, "").split(":"):
            code = _match_language(part)
            if code is not None:
                return code
    return DEFAULT_LANGUAGE


def _match_language(locale_name: str) -> str | None:
    """ "pt_BR.UTF-8" -> "pt_BR"; "de_AT" -> "de"; "C" -> None."""
    base = locale_name.split(".", maxsplit=1)[0].split("@", maxsplit=1)[0].strip()
    if not base or base in ("C", "POSIX"):
        return None
    if base in LANGUAGES:
        return base
    for code in LANGUAGES:
        if code.split("_")[0] == base.split("_")[0].lower():
            return code
    return None


def resolve_language(setting: str, environ: dict[str, str] | None = None) -> str:
    """Turn the Settings value (``"system"`` or a code) into a code that exists."""
    if setting in LANGUAGES:
        return setting
    return detect_system_language(environ)
