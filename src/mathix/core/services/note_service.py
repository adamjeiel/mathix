# SPDX-License-Identifier: GPL-3.0-only
"""Business rules for notes.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence
from uuid import UUID

from mathix.core.models import (
    Note,
)
from mathix.core.repositories import (
    FolderRepository,
    NoteRepository,
    RepositoryError,
)
from mathix.core.services.errors import ServiceError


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

    def read_note_content(self, note: Note) -> str:
        """Read the raw Markdown content of a note.

        Args:
            note: The note whose content should be read.

        Returns:
            The raw text content of the note.

        Raises:
            ServiceError: If the note cannot be read.
        """
        try:
            return self._note_repo.read_content(note)
        except RepositoryError as exc:
            raise ServiceError(str(exc)) from exc

    def write_note_content(self, note: Note, content: str) -> None:
        """Write raw Markdown content to a note.

        Args:
            note: The note whose content should be written.
            content: The raw Markdown text to write.

        Raises:
            ServiceError: If the note cannot be written.
        """
        try:
            self._note_repo.write_content(note, content)
        except RepositoryError as exc:
            raise ServiceError(str(exc)) from exc
