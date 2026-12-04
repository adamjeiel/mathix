# SPDX-License-Identifier: GPL-3.0-only
"""The Note model.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass(frozen=True, slots=True)
class Note:
    """A Markdown note stored as a `.md` file in the library.

    Notes are identified by UUID. The ``path`` is relative to the library root
    and includes the `.md` extension. Content is not stored in the model
    (it lives in the file); only metadata is kept here.
    """

    id: uuid.UUID
    library_id: uuid.UUID
    folder_id: Optional[uuid.UUID] = None
    title: str = ""
    path: Path = Path("")  # relative to library root, e.g., "folder/note.md"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    is_favorite: bool = False

    @staticmethod
    def create(
        library_id: uuid.UUID,
        title: str,
        folder_id: Optional[uuid.UUID] = None,
        path: Optional[Path] = None,
    ) -> Note:
        """Factory for a new note with generated UUID and timestamps."""
        now = datetime.now()
        note_id = uuid.uuid4()
        # Default path: title.md in the folder (or root if no folder)
        if path is None:
            safe_title = "".join(c for c in title if c.isalnum() or c in " -_").strip()
            safe_title = safe_title or "untitled"
            path = Path(f"{safe_title}.md")
        return Note(
            id=note_id,
            library_id=library_id,
            folder_id=folder_id,
            title=title,
            path=path,
            created_at=now,
            updated_at=now,
        )

    def with_title(self, title: str) -> Note:
        """Return a new note with updated title and timestamp."""
        return Note(
            id=self.id,
            library_id=self.library_id,
            folder_id=self.folder_id,
            title=title,
            path=self.path,
            created_at=self.created_at,
            updated_at=datetime.now(),
            is_favorite=self.is_favorite,
        )

    def with_folder(self, folder_id: Optional[uuid.UUID]) -> Note:
        """Return a new note moved to a different folder."""
        return Note(
            id=self.id,
            library_id=self.library_id,
            folder_id=folder_id,
            title=self.title,
            path=self.path,
            created_at=self.created_at,
            updated_at=datetime.now(),
            is_favorite=self.is_favorite,
        )

    def toggle_favorite(self) -> Note:
        """Return a new note with flipped favorite status."""
        return Note(
            id=self.id,
            library_id=self.library_id,
            folder_id=self.folder_id,
            title=self.title,
            path=self.path,
            created_at=self.created_at,
            updated_at=datetime.now(),
            is_favorite=not self.is_favorite,
        )
