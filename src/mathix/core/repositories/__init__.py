# SPDX-License-Identifier: GPL-3.0-only
"""Repository interfaces for the Mathix core domain.

Repositories define how domain objects are loaded and stored. Concrete
implementations live alongside platform code, keeping the core free of direct
filesystem access while preserving a clear persistence boundary.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Sequence
from uuid import UUID

from mathix.core.models import Folder, Library, Note, OrderingMode, Tag


class RepositoryError(Exception):
    """Base exception for repository failures."""


class LibraryRepository(ABC):
    """Persistence interface for libraries."""

    @abstractmethod
    def add(self, library: Library) -> None:
        """Register a new library."""

    @abstractmethod
    def get(self, library_id: UUID) -> Optional[Library]:
        """Retrieve a library by ID."""

    @abstractmethod
    def get_by_path(self, root_path: Path) -> Optional[Library]:
        """Retrieve a library by its root filesystem path."""

    @abstractmethod
    def list_all(self) -> Sequence[Library]:
        """Return all registered libraries."""

    @abstractmethod
    def update(self, library: Library) -> None:
        """Update an existing library (e.g., name, timestamps)."""

    @abstractmethod
    def remove(self, library_id: UUID) -> None:
        """Unregister a library (does not delete user files)."""

    @abstractmethod
    def set_active(self, library_id: Optional[UUID]) -> None:
        """Mark a library as the currently active one."""

    @abstractmethod
    def get_active(self) -> Optional[Library]:
        """Return the currently active library, if any."""


class FolderRepository(ABC):
    """Persistence interface for folders within a library."""

    @abstractmethod
    def add(self, folder: Folder) -> None:
        """Create a new folder."""

    @abstractmethod
    def get(self, folder_id: UUID) -> Optional[Folder]:
        """Retrieve a folder by ID."""

    @abstractmethod
    def get_children(self, parent_id: Optional[UUID]) -> Sequence[Folder]:
        """Return direct children of a folder (or root-level if None)."""

    @abstractmethod
    def get_all_in_library(self, library_id: UUID) -> Sequence[Folder]:
        """Return all folders in a library."""

    @abstractmethod
    def update(self, folder: Folder) -> None:
        """Update folder metadata (name, tags, ordering, parent)."""

    @abstractmethod
    def remove(self, folder_id: UUID) -> None:
        """Remove a folder (only if empty)."""

    @abstractmethod
    def set_ordering(
        self,
        parent_id: Optional[UUID],
        mode: OrderingMode,
        manual_order: Sequence[UUID] = (),
    ) -> None:
        """Update the ordering mode and manual order for a folder's children."""


class NoteRepository(ABC):
    """Persistence interface for notes within a library."""

    @abstractmethod
    def add(self, note: Note) -> None:
        """Create a new note (metadata only; content handled separately)."""

    @abstractmethod
    def get(self, note_id: UUID) -> Optional[Note]:
        """Retrieve a note by ID."""

    @abstractmethod
    def get_by_path(self, library_id: UUID, relative_path: Path) -> Optional[Note]:
        """Retrieve a note by its relative path within the library."""

    @abstractmethod
    def get_all_in_library(self, library_id: UUID) -> Sequence[Note]:
        """Return all notes in a library."""

    @abstractmethod
    def get_in_folder(self, folder_id: Optional[UUID]) -> Sequence[Note]:
        """Return notes directly inside a folder (or root if None)."""

    @abstractmethod
    def update(self, note: Note) -> None:
        """Update note metadata (title, folder, favorite, timestamps)."""

    @abstractmethod
    def remove(self, note_id: UUID) -> None:
        """Remove a note (metadata only; file deletion handled separately)."""

    @abstractmethod
    def search_by_title(self, library_id: UUID, query: str) -> Sequence[Note]:
        """Simple title search (case-insensitive substring match)."""


class TagRepository(ABC):
    """Persistence interface for tags."""

    @abstractmethod
    def add(self, tag: Tag) -> None:
        """Create a new tag."""

    @abstractmethod
    def get(self, tag_id: UUID) -> Optional[Tag]:
        """Retrieve a tag by ID."""

    @abstractmethod
    def get_by_name(self, library_id: UUID, name: str) -> Optional[Tag]:
        """Retrieve a tag by name within a library."""

    @abstractmethod
    def list_all(self, library_id: UUID) -> Sequence[Tag]:
        """Return all tags in a library."""

    @abstractmethod
    def update(self, tag: Tag) -> None:
        """Update a tag (name, color)."""

    @abstractmethod
    def remove(self, tag_id: UUID) -> None:
        """Remove a tag (only if not used by any folder)."""


# Re-export concrete implementations. Must stay after the abstract classes above
# (filesystem_impl imports them), so E402 is intentional until the file is split.
from mathix.core.repositories.filesystem_impl import (  # noqa: E402
    JsonFolderRepository,
    JsonLibraryRepository,
    JsonNoteRepository,
    JsonTagRepository,
)

__all__ = [
    "RepositoryError",
    "LibraryRepository",
    "FolderRepository",
    "NoteRepository",
    "TagRepository",
    "JsonLibraryRepository",
    "JsonFolderRepository",
    "JsonNoteRepository",
    "JsonTagRepository",
]
