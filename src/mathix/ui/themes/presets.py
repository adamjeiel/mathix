# SPDX-License-Identifier: GPL-3.0-only
"""Ready-made color schemes (no Qt).

A scheme is a complete ``appearance.toml``: Gruvbox is what Mathix generates by default, the
others are files shipped in ``ui/resources/themes``. Applying one writes it over the user's
appearance file (the old file is kept next to it as ``appearance.toml.bak``), so the file stays
the one place where the look is defined and the user can keep editing it afterwards.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from mathix.platform.atomic_write import atomic_write_bytes, atomic_write_text
from mathix.ui.themes.appearance import appearance_path, default_appearance_text

BACKUP_SUFFIX = ".bak"


@dataclass(frozen=True, slots=True)
class Preset:
    """One ready-made scheme; ``name`` is a proper name, so it is not translated."""

    id: str
    name: str


DEFAULT_PRESET = "gruvbox"
PRESETS = (
    Preset(DEFAULT_PRESET, "Gruvbox"),
    Preset("catppuccin", "Catppuccin"),
    Preset("e-ink", "E-Ink"),
    Preset("ecology-green", "Ecology Green"),
    Preset("gran-turismo", "Gran Turismo"),
)


def preset_by_id(preset_id: str) -> Preset:
    """The scheme called ``preset_id``; ``KeyError`` if there is none."""
    for preset in PRESETS:
        if preset.id == preset_id:
            return preset
    raise KeyError(preset_id)


def preset_text(preset_id: str) -> str:
    """The appearance file text of a scheme."""
    preset = preset_by_id(preset_id)
    if preset.id == DEFAULT_PRESET:
        return default_appearance_text()
    folder = resources.files("mathix.ui.resources").joinpath("themes")
    return folder.joinpath(f"{preset.id}.toml").read_text(encoding="utf-8")


def backup_path(path: Path) -> Path:
    """Where the previous appearance file is kept when a scheme replaces it."""
    return path.with_name(path.name + BACKUP_SUFFIX)


def current_preset_id(path: Path | None = None) -> str | None:
    """Which scheme the appearance file holds, or ``None`` if it is the user's own mix.

    Only the values count, not the comments or the spacing. A missing file is the default.
    """
    path = path or appearance_path()
    try:
        current = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return DEFAULT_PRESET
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return None
    for preset in PRESETS:
        if tomllib.loads(preset_text(preset.id)) == current:
            return preset.id
    return None


def apply_preset(preset_id: str, path: Path | None = None) -> Path:
    """Write a scheme as the appearance file, keeping the old one as ``.bak``; return the path.

    Raises ``KeyError`` for an unknown scheme and ``OSError`` if the files cannot be written.
    """
    path = path or appearance_path()
    text = preset_text(preset_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        atomic_write_bytes(backup_path(path), path.read_bytes())
    atomic_write_text(path, text)
    return path
