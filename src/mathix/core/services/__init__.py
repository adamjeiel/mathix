# SPDX-License-Identifier: GPL-3.0-only
"""Application services for the Mathix core domain.

Services coordinate domain models and repositories to implement use cases such
as library management, folder organization, and note operations. They contain
business rules but must not depend on the UI or on platform-specific modules.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence
from uuid import UUID

from mathix.core.models import (
    Folder,
    Library,
    Note,
    OrderingMode,
    Tag,
    TagColor,
)
from mathix.core.repositories import (
    FolderRepository,
    LibraryRepository,
    NoteRepository,
    RepositoryError,
    TagRepository,
)


class ServiceError(Exception):
    """Base exception for service-layer failures."""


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
        # Library is immutable; create updated instance
        updated = Library(
            id=library.id,
            name=new_name,
            root_path=library.root_path,
            created_at=library.created_at,
            updated_at=library.updated_at,  # Note: would need a proper update method
        )
        # Since Library is frozen, we'd need a with_name method or similar
        # For now, this demonstrates the pattern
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
        updated = Folder(
            id=folder.id,
            library_id=folder.library_id,
            name=new_name,
            parent_id=folder.parent_id,
            tag_ids=folder.tag_ids,
            ordering_mode=folder.ordering_mode,
            manual_order=folder.manual_order,
            created_at=folder.created_at,
            updated_at=folder.updated_at,
        )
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
        updated = Folder(
            id=folder.id,
            library_id=folder.library_id,
            name=folder.name,
            parent_id=new_parent_id,
            tag_ids=folder.tag_ids,
            ordering_mode=folder.ordering_mode,
            manual_order=folder.manual_order,
            created_at=folder.created_at,
            updated_at=folder.updated_at,
        )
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


class NoteService:
    """Business logic for note management within a library."""

    def __init__(
        self,
        note_repo: NoteRepository,
        folder_repo: FolderRepository,
    ) -> None:
        self._note_repo = note_repo
        self._folder_repo = folder_repo

    def create_note(
        self,
        library_id: UUID,
        title: str,
        folder_id: Optional[UUID] = None,
    ) -> Note:
        """Create a new note in the library."""
        # Validate folder exists if provided
        if folder_id is not None and self._folder_repo.get(folder_id) is None:
            raise ServiceError(f"Folder {folder_id} not found")
        note = Note.create(library_id, title, folder_id)
        self._note_repo.add(note)
        return note

    def get_note(self, note_id: UUID) -> Optional[Note]:
        """Retrieve a note by ID."""
        return self._note_repo.get(note_id)

    def get_note_by_path(self, library_id: UUID, relative_path: Path) -> Optional[Note]:
        """Retrieve a note by its relative path."""
        return self._note_repo.get_by_path(library_id, relative_path)

    def get_all_notes(self, library_id: UUID) -> Sequence[Note]:
        """Return all notes in a library."""
        return self._note_repo.get_all_in_library(library_id)

    def get_notes_in_folder(self, folder_id: Optional[UUID]) -> Sequence[Note]:
        """Return notes directly inside a folder (or root if None)."""
        return self._note_repo.get_in_folder(folder_id)

    def rename_note(self, note_id: UUID, new_title: str) -> Note:
        """Rename a note."""
        note = self._note_repo.get(note_id)
        if note is None:
            raise ServiceError(f"Note {note_id} not found")
        updated = note.with_title(new_title)
        self._note_repo.update(updated)
        return updated

    def move_note(self, note_id: UUID, new_folder_id: Optional[UUID]) -> Note:
        """Move a note to a different folder."""
        note = self._note_repo.get(note_id)
        if note is None:
            raise ServiceError(f"Note {note_id} not found")
        if new_folder_id is not None and self._folder_repo.get(new_folder_id) is None:
            raise ServiceError(f"Folder {new_folder_id} not found")
        updated = note.with_folder(new_folder_id)
        self._note_repo.update(updated)
        return updated

    def toggle_favorite(self, note_id: UUID) -> Note:
        """Toggle a note's favorite status."""
        note = self._note_repo.get(note_id)
        if note is None:
            raise ServiceError(f"Note {note_id} not found")
        updated = note.toggle_favorite()
        self._note_repo.update(updated)
        return updated

    def delete_note(self, note_id: UUID) -> None:
        """Delete a note (metadata only)."""
        if self._note_repo.get(note_id) is None:
            raise ServiceError(f"Note {note_id} not found")
        self._note_repo.remove(note_id)

    def search_notes(self, library_id: UUID, query: str) -> Sequence[Note]:
        """Search notes by title (case-insensitive substring)."""
        if not query.strip():
            return []
        return self._note_repo.search_by_title(library_id, query.strip())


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
