# SPDX-License-Identifier: GPL-3.0-only
"""Remember which note was open when Mathix closed (no Qt).

Kept in its own small file next to the settings, because it is not a preference: the
user never edits it. A missing or damaged file simply means "nothing to reopen".
"""

from __future__ import annotations

import json
from pathlib import Path

from mathix.platform.atomic_write import atomic_write_text
from mathix.platform.paths import config_dir

_KEY = "last_note"


def _session_path() -> Path:
    return config_dir() / "session.json"


def load_last_note() -> Path | None:
    """The note open last time, or ``None`` (no record, damaged file, or wrong type)."""
    try:
        data = json.loads(_session_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    value = data.get(_KEY) if isinstance(data, dict) else None
    return Path(value) if isinstance(value, str) and value else None


def save_last_note(path: Path | None) -> None:
    """Record the open note (``None`` forgets it). Failing to write is not an error."""
    try:
        config_dir().mkdir(parents=True, exist_ok=True)
        text = json.dumps({_KEY: str(path) if path else ""}, ensure_ascii=False)
        atomic_write_text(_session_path(), text)
    except OSError:
        pass


def is_inside(path: Path, folder: Path) -> bool:
    """True when ``path`` is a file that lives under ``folder``."""
    try:
        return path.is_file() and path.resolve().is_relative_to(folder.resolve())
    except OSError:
        return False
