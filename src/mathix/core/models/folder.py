# SPDX-License-Identifier: GPL-3.0-only
"""The Folder model.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Iterable, Optional

from mathix.core.models.enums import OrderingMode, TagColor


@dataclass(frozen=True, slots=True)
class Folder:
    """A directory within a library, supporting hierarchy, tags, and custom ordering.

    Folders form a tree structure via ``parent_id`` (None for root-level folders).
    Ordering of children is controlled by ``ordering_mode`` and, when manual,
    by the ``manual_order`` list of child IDs. Tags provide color coding.
    """

    id: uuid.UUID
    library_id: uuid.UUID
    name: str
    parent_id: Optional[uuid.UUID] = None
    tag_ids: tuple[uuid.UUID, ...] = field(default_factory=tuple)
    ordering_mode: OrderingMode = OrderingMode.ALPHABETICAL
    manual_order: tuple[uuid.UUID, ...] = field(default_factory=tuple)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    @staticmethod
    def create(
        library_id: uuid.UUID,
        name: str,
        parent_id: Optional[uuid.UUID] = None,
    ) -> Folder:
        """Factory for a new folder with generated UUID and timestamps."""
        now = datetime.now()
        return Folder(
            id=uuid.uuid4(),
            library_id=library_id,
            name=name,
            parent_id=parent_id,
            created_at=now,
            updated_at=now,
        )

    def with_tags(self, tag_ids: Iterable[uuid.UUID]) -> Folder:
        """Return a new folder with the given tag IDs (immutable update)."""
        return Folder(
            id=self.id,
            library_id=self.library_id,
            name=self.name,
            parent_id=self.parent_id,
            tag_ids=tuple(tag_ids),
            ordering_mode=self.ordering_mode,
            manual_order=self.manual_order,
            created_at=self.created_at,
            updated_at=datetime.now(),
        )

    def with_ordering(self, mode: OrderingMode, manual_order: Iterable[uuid.UUID] = ()) -> Folder:
        """Return a new folder with updated ordering settings."""
        return Folder(
            id=self.id,
            library_id=self.library_id,
            name=self.name,
            parent_id=self.parent_id,
            tag_ids=self.tag_ids,
            ordering_mode=mode,
            manual_order=tuple(manual_order) if mode == OrderingMode.MANUAL else tuple(),
            created_at=self.created_at,
            updated_at=datetime.now(),
        )

    def with_name(self, name: str) -> Folder:
        """Return a new folder with updated name."""
        return replace(self, name=name, updated_at=datetime.now())

    def with_parent(self, parent_id: Optional[uuid.UUID]) -> Folder:
        """Return a new folder with updated parent."""
        return replace(self, parent_id=parent_id, updated_at=datetime.now())

    def effective_color(self) -> TagColor:
        """Compute the folder's effective color from its tags.

        Rules:
        - No tags -> NONE
        - One tag -> that tag's color
        - Two tags with different colors -> special "split" indicator (handled by UI)
        - Three or more tags -> first tag's color (UI may show indicator)
        """
        if not self.tag_ids:
            return TagColor.NONE
        # The actual color resolution requires tag objects; this is a placeholder.
        # The service layer will resolve tag_ids to Tag objects and compute the color.
        return TagColor.NONE
