# SPDX-License-Identifier: GPL-3.0-only
"""The Library model: a notes folder registered in Mathix.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Library:
    """A root directory containing a collection of notes and folders.

    A library is identified by a UUID and has a user-visible name. The
    ``root_path`` is the absolute filesystem path chosen by the user. Only
    one library can be active at a time in the application.
    """

    id: uuid.UUID
    name: str
    root_path: Path
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    @staticmethod
    def create(name: str, root_path: Path) -> Library:
        """Factory for a new library with generated UUID and timestamps."""
        now = datetime.now()
        return Library(
            id=uuid.uuid4(),
            name=name,
            root_path=root_path.resolve(),
            created_at=now,
            updated_at=now,
        )

    def with_name(self, name: str) -> Library:
        """Return a new library with updated name."""
        return replace(self, name=name, updated_at=datetime.now())

    def metadata_dir(self) -> Path:
        """Return the path to the library's hidden metadata directory (`.mathix`)."""
        return self.root_path / ".mathix"

    def notes_dir(self) -> Path:
        """Return the path to the library's notes root (same as root_path)."""
        return self.root_path
