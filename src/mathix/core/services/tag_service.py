# SPDX-License-Identifier: GPL-3.0-only
"""Business rules for tags.
"""

from __future__ import annotations

from typing import Optional, Sequence
from uuid import UUID

from mathix.core.models import (
    Tag,
    TagColor,
)
from mathix.core.repositories import (
    TagRepository,
)
from mathix.core.services.errors import ServiceError


class TagService:
    """Business logic for tag management."""

    def __init__(self, tag_repo: TagRepository) -> None:
        self._tag_repo = tag_repo

    def create_tag(self, library_id: UUID, name: str, color: TagColor = TagColor.NONE) -> Tag:
        """Create a new tag."""
        # Check for duplicate name in library
        existing = self._tag_repo.get_by_name(library_id, name)
        if existing is not None:
            raise ServiceError(f"Tag '{name}' already exists in this library")
        tag = Tag.create(name, color)
        # Note: Tag doesn't have library_id in model; would need to add it or store separately
        # For now, we'll store library_id in a separate mapping or extend Tag model
        self._tag_repo.add(tag)
        return tag

    def get_tag(self, tag_id: UUID) -> Optional[Tag]:
        """Retrieve a tag by ID."""
        return self._tag_repo.get(tag_id)

    def list_tags(self, library_id: UUID) -> Sequence[Tag]:
        """Return all tags in a library."""
        return self._tag_repo.list_all(library_id)

    def rename_tag(self, tag_id: UUID, new_name: str) -> Tag:
        """Rename a tag."""
        tag = self._tag_repo.get(tag_id)
        if tag is None:
            raise ServiceError(f"Tag {tag_id} not found")
        # Check for duplicate name
        # Would need library_id to check properly
        updated = Tag(
            id=tag.id,
            name=new_name,
            color=tag.color,
        )
        self._tag_repo.update(updated)
        return updated

    def recolor_tag(self, tag_id: UUID, color: TagColor) -> Tag:
        """Change a tag's color."""
        tag = self._tag_repo.get(tag_id)
        if tag is None:
            raise ServiceError(f"Tag {tag_id} not found")
        updated = Tag(
            id=tag.id,
            name=tag.name,
            color=color,
        )
        self._tag_repo.update(updated)
        return updated

    def delete_tag(self, tag_id: UUID) -> None:
        """Delete a tag (only if not used by any folder)."""
        # The repository's remove method should enforce this
        self._tag_repo.remove(tag_id)
