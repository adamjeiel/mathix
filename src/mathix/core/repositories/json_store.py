# SPDX-License-Identifier: GPL-3.0-only
"""Shared base for repositories that keep JSON files in a library's .mathix folder.
"""

from __future__ import annotations

import json
from pathlib import Path

from mathix.platform.atomic_write import atomic_write_text
from mathix.platform.filesystem import ensure_dir
from mathix.platform.paths import library_metadata_dir


class JsonFileRepository:
    """Base class for JSON file repositories within a library's .mathix dir."""

    def __init__(self, library_root: Path, filename: str) -> None:
        self._file_path = library_metadata_dir(library_root) / filename
        ensure_dir(self._file_path.parent)

    def _load(self) -> list:
        if not self._file_path.exists():
            return []
        try:
            with self._file_path.open("r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []

    def _save(self, data: list) -> None:
        content = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
        atomic_write_text(self._file_path, content)
