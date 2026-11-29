# SPDX-License-Identifier: GPL-3.0-only
"""Domain models for Mathix.

This module defines the pure data structures that represent the core concepts
of the application: libraries, folders, notes, and tags. Models are intentionally
free of I/O, UI, or business logic so they can be created, compared, and tested
cheaply in isolation. All persistence concerns live in the repository layer.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Iterable, Optional

# ... dentro de Library ...
    def with_name(self, name: str) -> Library:
        """Return a new library with updated name."""
        return replace(self, name=name, updated_at=datetime.now())

# ... dentro de Folder ...
    def with_name(self, name: str) -> Folder:
        """Return a new folder with updated name."""
        return replace(self, name=name, updated_at=datetime.now())

    def with_parent(self, parent_id: Optional[uuid.UUID]) -> Folder:
        """Return a new folder with updated parent."""
        return replace(self, parent_id=parent_id, updated_at=datetime.now())


class OrderingMode(Enum):
    """Supported ordering modes for folders and notes."""

    ALPHABETICAL = "alphabetical"
    LAST_MODIFIED = "last_modified"
    MANUAL = "manual"


class TagColor(Enum):
    """Predefined tag colors used for folder visual representation.

    Each color has a hex value for UI rendering. The special ``NONE`` value
    represents the absence of a color (default folder appearance).
    """

    NONE = "#000000"
    RED = "#E53935"
    ORANGE = "#FB8C00"
    YELLOW = "#FDD835"
    GREEN = "#43A047"
    TEAL = "#00897B"
    BLUE = "#1E88E5"
    INDIGO = "#3949AB"
    PURPLE = "#8E24AA"
    PINK = "#D81B60"

    @property
    def hex(self) -> str:
        """Return the hex color string."""
        return self.value


@dataclass(frozen=True, slots=True)
class Tag:
    """A label that can be attached to folders for color coding.

    Tags are identified by a stable UUID so they can be renamed without
    breaking associations. The color determines the folder's visual accent.
    """

    id: uuid.UUID
    name: str
    color: TagColor = TagColor.NONE

    @staticmethod
    def create(name: str, color: TagColor = TagColor.NONE) -> Tag:
        """Factory for a new tag with a generated UUID."""
        return Tag(id=uuid.uuid4(), name=name, color=color)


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


# Type alias for collections of tags used in color resolution.
from typing import Iterable
