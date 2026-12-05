# SPDX-License-Identifier: GPL-3.0-only
"""Abstract repository interfaces (what the services need from storage)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from pathlib import Path
from uuid import UUID

from mathix.core.models import Library


class RepositoryError(Exception):
    """Base exception for repository failures."""


class LibraryRepository(ABC):
    """Persistence interface for libraries."""

    @abstractmethod
    def add(self, library: Library) -> None:
        """Register a new library."""

    @abstractmethod
    def get(self, library_id: UUID) -> Library | None:
        """Retrieve a library by ID."""

    @abstractmethod
    def get_by_path(self, root_path: Path) -> Library | None:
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
    def set_active(self, library_id: UUID | None) -> None:
        """Mark a library as the currently active one."""

    @abstractmethod
    def get_active(self) -> Library | None:
        """Return the currently active library, if any."""
