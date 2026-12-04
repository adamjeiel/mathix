# SPDX-License-Identifier: GPL-3.0-only
"""Business rules for folders.
"""

from __future__ import annotations

from typing import Optional, Sequence
from uuid import UUID

from mathix.core.models import (
    Folder,
    OrderingMode,
    TagColor,
)
from mathix.core.repositories import (
    FolderRepository,
    TagRepository,
)
from mathix.core.services.errors import ServiceError


class FolderService:
    """Business logic for folder management within a library."""

    def __init__(
        self,
        folder_repo: FolderRepository,
        tag_repo: TagRepository,
    ) -> None:
        self._folder_repo = folder_repo
        self._tag_repo = tag_repo

    def create_folder(
        self,
        library_id: UUID,
        name: str,
        parent_id: Optional[UUID] = None,
    ) -> Folder:
        """Create a new folder in the library."""
        folder = Folder.create(library_id, name, parent_id)
        self._folder_repo.add(folder)
        return folder

    def get_folder(self, folder_id: UUID) -> Optional[Folder]:
        """Retrieve a folder by ID."""
        return self._folder_repo.get(folder_id)

    def get_children(self, parent_id: Optional[UUID]) -> Sequence[Folder]:
        """Return direct children of a folder (or root-level if None)."""
        return self._folder_repo.get_children(parent_id)

    def get_all_folders(self, library_id: UUID) -> Sequence[Folder]:
        """Return all folders in a library."""
        return self._folder_repo.get_all_in_library(library_id)

    def rename_folder(self, folder_id: UUID, new_name: str) -> Folder:
        """Rename a folder."""
        folder = self._folder_repo.get(folder_id)
        if folder is None:
            raise ServiceError(f"Folder {folder_id} not found")
        updated = folder.with_name(new_name)
        self._folder_repo.update(updated)
        return updated

    def move_folder(self, folder_id: UUID, new_parent_id: Optional[UUID]) -> Folder:
        """Move a folder to a different parent."""
        folder = self._folder_repo.get(folder_id)
        if folder is None:
            raise ServiceError(f"Folder {folder_id} not found")
        # Prevent moving a folder into its own descendant
        if self._would_create_cycle(folder_id, new_parent_id):
            raise ServiceError("Cannot move folder into its own descendant")
        updated = folder.with_parent(new_parent_id)
        self._folder_repo.update(updated)
        return updated

    def _would_create_cycle(self, folder_id: UUID, new_parent_id: Optional[UUID]) -> bool:
        """Check if moving folder_id under new_parent_id would create a cycle."""
        if new_parent_id is None:
            return False
        current = new_parent_id
        while current is not None:
            if current == folder_id:
                return True
            parent = self._folder_repo.get(current)
            current = parent.parent_id if parent else None
        return False

    def set_folder_tags(self, folder_id: UUID, tag_ids: Sequence[UUID]) -> Folder:
        """Assign tags to a folder (replaces existing tags)."""
        folder = self._folder_repo.get(folder_id)
        if folder is None:
            raise ServiceError(f"Folder {folder_id} not found")
        # Validate all tag IDs exist
        for tag_id in tag_ids:
            if self._tag_repo.get(tag_id) is None:
                raise ServiceError(f"Tag {tag_id} not found")
        updated = folder.with_tags(tag_ids)
        self._folder_repo.update(updated)
        return updated

    def set_folder_ordering(
        self,
        parent_id: Optional[UUID],
        mode: OrderingMode,
        manual_order: Sequence[UUID] = (),
    ) -> None:
        """Set the ordering mode for a folder's children."""
        if mode == OrderingMode.MANUAL:
            # Validate that all IDs in manual_order are actual children
            children = self._folder_repo.get_children(parent_id)
            child_ids = {c.id for c in children}
            for uid in manual_order:
                if uid not in child_ids:
                    raise ServiceError(f"Child {uid} not found in folder {parent_id}")
        self._folder_repo.set_ordering(parent_id, mode, manual_order)

    def delete_folder(self, folder_id: UUID) -> None:
        """Delete a folder (only if empty)."""
        folder = self._folder_repo.get(folder_id)
        if folder is None:
            raise ServiceError(f"Folder {folder_id} not found")
        children = self._folder_repo.get_children(folder_id)
        if children:
            raise ServiceError("Cannot delete non-empty folder")
        self._folder_repo.remove(folder_id)

    def get_folder_effective_color(self, folder_id: UUID) -> TagColor:
        """Compute the folder's effective color from its tags.

        Rules:
        - No tags -> NONE
        - One tag -> that tag's color
        - Two tags with different colors -> special "split" (returns first, UI handles split)
        - Three or more tags -> first tag's color
        """
        folder = self._folder_repo.get(folder_id)
        if folder is None:
            return TagColor.NONE

        if not folder.tag_ids:
            return TagColor.NONE

        # Resolve tag IDs to colors
        colors = []
        for tag_id in folder.tag_ids:
            tag = self._tag_repo.get(tag_id)
            if tag:
                colors.append(tag.color)

        if not colors:
            return TagColor.NONE
        if len(colors) == 1:
            return colors[0]
        # Two or more: return first color; UI will handle split for exactly two different colors
        return colors[0]
