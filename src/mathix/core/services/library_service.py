# SPDX-License-Identifier: GPL-3.0-only
"""Business rules for libraries.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence
from uuid import UUID

from mathix.core.models import (
    Library,
)
from mathix.core.repositories import (
    LibraryRepository,
)
from mathix.core.services.errors import ServiceError


class LibraryService:
    """Business logic for library management."""

    def __init__(self, repo: LibraryRepository) -> None:
        self._repo = repo

    def create_library(self, name: str, root_path: Path) -> Library:
        """Create and register a new library.

        Args:
            name: User-visible library name.
            root_path: Absolute path to the library root directory.

        Returns:
            The created Library instance.

        Raises:
            ServiceError: If a library already exists at the given path.
        """
        # Check for duplicate path
        existing = self._repo.get_by_path(root_path.resolve())
        if existing is not None:
            raise ServiceError(f"Library already registered at {root_path}")

        library = Library.create(name, root_path)
        self._repo.add(library)
        return library

    def open_library(self, root_path: Path) -> Library:
        """Open (or create and register) a library at the given path.

        If a library already exists at the resolved path, it is activated and
        returned. Otherwise a new library is created, registered, and activated.

        Args:
            root_path: Absolute path to the library root directory.

        Returns:
            The Library instance that is now active.
        """
        resolved = root_path.resolve()
        existing = self._repo.get_by_path(resolved)
        if existing is not None:
            self._repo.set_active(existing.id)
            return existing
        library = Library.create(resolved.name or "Library", resolved)
        self._repo.add(library)
        self._repo.set_active(library.id)
        return library

    def get_library(self, library_id: UUID) -> Optional[Library]:
        """Retrieve a library by ID."""
        return self._repo.get(library_id)

    def list_libraries(self) -> Sequence[Library]:
        """Return all registered libraries."""
        return self._repo.list_all()

    def rename_library(self, library_id: UUID, new_name: str) -> Library:
        """Rename a library."""
        library = self._repo.get(library_id)
        if library is None:
            raise ServiceError(f"Library {library_id} not found")
        updated = library.with_name(new_name)
        self._repo.update(updated)
        return updated

    def unregister_library(self, library_id: UUID) -> None:
        """Unregister a library (does not delete user files)."""
        if self._repo.get(library_id) is None:
            raise ServiceError(f"Library {library_id} not found")
        self._repo.remove(library_id)

    def set_active_library(self, library_id: Optional[UUID]) -> None:
        """Set the active library (or None to clear)."""
        if library_id is not None and self._repo.get(library_id) is None:
            raise ServiceError(f"Library {library_id} not found")
        self._repo.set_active(library_id)

    def get_active_library(self) -> Optional[Library]:
        """Get the currently active library."""
        return self._repo.get_active()
