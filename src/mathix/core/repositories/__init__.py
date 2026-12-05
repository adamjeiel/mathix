# SPDX-License-Identifier: GPL-3.0-only
"""Repository interfaces for the Mathix core domain.

Repositories define how domain objects are loaded and stored. Concrete
implementations live alongside platform code, keeping the core free of direct
filesystem access while preserving a clear persistence boundary."""

from __future__ import annotations

from mathix.core.repositories.base import LibraryRepository, RepositoryError
from mathix.core.repositories.json_library import JsonLibraryRepository

__all__ = ["JsonLibraryRepository", "LibraryRepository", "RepositoryError"]
