# SPDX-License-Identifier: GPL-3.0-only
"""Application services for the Mathix core domain.

Services coordinate domain models and repositories to implement use cases such
as library management, folder organization, and note operations. They contain
business rules but must not depend on the UI or on platform-specific modules."""

from __future__ import annotations

from mathix.core.services.errors import ServiceError
from mathix.core.services.folder_service import FolderService
from mathix.core.services.library_service import LibraryService
from mathix.core.services.note_service import NoteService
from mathix.core.services.tag_service import TagService

__all__ = ["FolderService", "LibraryService", "NoteService", "ServiceError", "TagService"]
