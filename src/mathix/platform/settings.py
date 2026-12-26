# SPDX-License-Identifier: GPL-3.0-only
"""The user's settings as one typed object, with validation (no Qt).

``Settings`` lists every preference the Settings window offers, with its default.
``settings_from_dict`` turns whatever is in the config file into a valid
``Settings``: a missing key gets its default and a wrong type or an
out-of-range number is replaced or clamped, so a hand-edited or corrupted file
can never crash the app. Reading and writing the file is done in
``platform/config.py`` (``load_settings`` / ``save_settings``).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, fields
from typing import Any

from mathix.i18n import LANGUAGES, SYSTEM_LANGUAGE

STARTUP_LAST = "last"  # reopen the library used last time
STARTUP_FOLDER = "folder"  # always open one chosen folder
STARTUP_MODES = (STARTUP_LAST, STARTUP_FOLDER)
DEFAULT_ATTACHMENT_FOLDER = "Anexos"
_BAD_FOLDER_CHARS = set('<>:"|?*\0')


def clean_attachment_folder(value: str) -> str:
    """A folder name inside the library for pasted images, or the default if it is not valid.

    It must be a relative path (``Anexos``, ``midia/imagens``): no drive, no leading ``/``,
    no ``..`` and none of the characters ``< > : " | ? *``.
    """
    text = value.strip().replace("\\", "/")
    absolute = text.startswith("/")
    text = text.rstrip("/")
    parts = [part.strip() for part in text.split("/")]
    bad = (
        not text
        or absolute
        or any(not part or part in (".", "..") for part in parts)
        or any(char in _BAD_FOLDER_CHARS or ord(char) < 32 for char in text)
    )
    return DEFAULT_ATTACHMENT_FOLDER if bad else "/".join(parts)


@dataclass(frozen=True, slots=True)
class Settings:
    """Every user preference, with its default value."""

    # General
    startup_mode: str = STARTUP_LAST
    startup_folder: str = ""
    language: str = SYSTEM_LANGUAGE  # "system" or a code from mathix.i18n.LANGUAGES
    # Editor
    editor_font_family: str = ""  # "" = the application's default font
    editor_font_size: int = 11
    autosave_interval_ms: int = 1000
    show_grid: bool = True
    show_line_numbers: bool = True
    justify_text: bool = True  # stretch wrapped lines to both margins (can be turned off)
    # Permissions: Mathix changes the text of a note by itself only when the user said yes.
    auto_align_tables: bool = False  # even out a table's columns when the cursor leaves it
    relink_images_on_move: bool = False  # fix a note's image links when it is moved
    show_formula_popup: bool = True  # draw the formula under the cursor in a small card
    click_to_edit: bool = True  # a click on the read-only preview goes back to the editor
    attachment_folder: str = DEFAULT_ATTACHMENT_FOLDER  # pasted images go here (in the library)
    # Appearance
    theme: str = "system"  # "system" (follow the desktop), "dark" or "light"
    ui_font_size: int = 11
    sidebar_compact: bool = True  # False = sidebar always visible next to the editor
    sidebar_hide_delay_ms: int = 600
    animations: bool = True  # fades, slides and button feedback (False = instant)
    sidebar_width: int = 280  # pixels; changed by dragging the sidebar edge
    # First run
    onboarding_done: bool = False  # the welcome questions were answered (or skipped)
    # Backup
    backup_enabled: bool = True
    backup_interval_minutes: int = 10
    backup_keep: int = 10
    backup_directory: str = ""  # "" = ~/.mathix/backups


# The only values a text setting may have (when it is a choice and not free text).
CHOICES: dict[str, tuple[str, ...]] = {
    "startup_mode": STARTUP_MODES,
    "language": (SYSTEM_LANGUAGE, *LANGUAGES),
    "theme": ("system", "dark", "light"),
}

# (minimum, maximum) for every number; also used by the Settings window.
LIMITS: dict[str, tuple[int, int]] = {
    "editor_font_size": (8, 32),
    "autosave_interval_ms": (500, 10_000),
    "ui_font_size": (8, 24),
    "sidebar_hide_delay_ms": (200, 3_000),
    "sidebar_width": (180, 600),
    "backup_interval_minutes": (1, 120),
    "backup_keep": (1, 100),
}


def settings_to_dict(settings: Settings) -> dict[str, Any]:
    """Plain dictionary, ready for JSON."""
    return asdict(settings)


def _clean(name: str, value: Any, default: Any) -> Any:
    """Return ``value`` if it is valid for the setting, otherwise a safe replacement."""
    if isinstance(default, bool):
        return value if isinstance(value, bool) else default
    if isinstance(default, int):
        if isinstance(value, bool) or not isinstance(value, int):
            return default
        low, high = LIMITS.get(name, (value, value))
        return max(low, min(high, value))
    if not isinstance(value, str):
        return default
    if name == "attachment_folder":
        value = clean_attachment_folder(value)
    choices = CHOICES.get(name)
    return default if choices is not None and value not in choices else value


def settings_from_dict(data: Mapping[str, Any]) -> Settings:
    """Build valid ``Settings`` from loose data (unknown keys are ignored)."""
    defaults = Settings()
    values = {
        field.name: _clean(
            field.name,
            data.get(field.name, getattr(defaults, field.name)),
            getattr(defaults, field.name),
        )
        for field in fields(Settings)
    }
    return Settings(**values)
