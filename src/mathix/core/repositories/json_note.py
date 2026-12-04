# SPDX-License-Identifier: GPL-3.0-only
"""JSON implementation of note metadata (legacy storage).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence
from uuid import UUID

from mathix.core.models import (
    Note,
)
from mathix.core.repositories.base import (
    NoteRepository,
    RepositoryError,
)
from mathix.core.repositories.json_store import JsonFileRepository
from mathix.core.repositories.serialization import (
    datetime_to_iso,
    iso_to_datetime,
    path_to_str,
    str_to_path,
    str_to_uuid,
    uuid_to_str,
)
from mathix.platform.atomic_write import atomic_write_text


class JsonNoteRepository(JsonFileRepository, NoteRepository):
    """Note metadata stored in .mathix/notes.json."""

    def __init__(self, library_root: Path) -> None:
        super().__init__(library_root, "notes.json")

    def _note_to_dict(self, note: Note) -> dict:
        return {
            "id": uuid_to_str(note.id),
            "library_id": uuid_to_str(note.library_id),
            "folder_id": uuid_to_str(note.folder_id) if note.folder_id else None,
            "title": note.title,
            "path": path_to_str(note.path),
            "created_at": datetime_to_iso(note.created_at),
            "updated_at": datetime_to_iso(note.updated_at),
            "is_favorite": note.is_favorite,
        }

    def _dict_to_note(self, d: dict) -> Note:
        return Note(
            id=str_to_uuid(d["id"]),
            library_id=str_to_uuid(d["library_id"]),
            folder_id=str_to_uuid(d["folder_id"]) if d.get("folder_id") else None,
            title=d["title"],
            path=str_to_path(d["path"]),
            created_at=iso_to_datetime(d["created_at"]),
            updated_at=iso_to_datetime(d["updated_at"]),
            is_favorite=d.get("is_favorite", False),
        )

    def add(self, note: Note) -> None:
        data = self._load()
        if any(str_to_uuid(d["id"]) == note.id for d in data):
            raise RepositoryError(f"Note {note.id} already exists")
        data.append(self._note_to_dict(note))
        self._save(data)

    def get(self, note_id: UUID) -> Optional[Note]:
        data = self._load()
        for d in data:
            if str_to_uuid(d["id"]) == note_id:
                return self._dict_to_note(d)
        return None

    def get_by_path(self, library_id: UUID, relative_path: Path) -> Optional[Note]:
        data = self._load()
        path_str = str(relative_path)
        for d in data:
            if d["library_id"] == str(library_id) and d["path"] == path_str:
                return self._dict_to_note(d)
        return None

    def get_all_in_library(self, library_id: UUID) -> Sequence[Note]:
        data = self._load()
        lib_id_str = str(library_id)
        return [self._dict_to_note(d) for d in data if d["library_id"] == lib_id_str]

    def get_in_folder(self, folder_id: Optional[UUID]) -> Sequence[Note]:
        data = self._load()
        fid_str = str(folder_id) if folder_id else None
        return [self._dict_to_note(d) for d in data if (d.get("folder_id") == fid_str)]

    def update(self, note: Note) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if str_to_uuid(d["id"]) == note.id:
                data[i] = self._note_to_dict(note)
                self._save(data)
                return
        raise RepositoryError(f"Note {note.id} not found")

    def remove(self, note_id: UUID) -> None:
        data = self._load()
        data = [d for d in data if str_to_uuid(d["id"]) != note_id]
        self._save(data)

    def search_by_title(self, library_id: UUID, query: str) -> Sequence[Note]:
        data = self._load()
        lib_id_str = str(library_id)
        query_lower = query.lower()
        return [
            self._dict_to_note(d)
            for d in data
            if d["library_id"] == lib_id_str and query_lower in d["title"].lower()
        ]

    def read_content(self, note: Note) -> str:
        """Read the raw Markdown content of a note from its .md file.

        Args:
            note: The note whose content should be read.

        Returns:
            The raw text content of the note file.

        Raises:
            RepositoryError: If the file cannot be read.
        """
        file_path = self._file_path.parent / note.path
        try:
            return file_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise RepositoryError(f"Failed to read note {note.id}: {exc}") from exc

    def write_content(self, note: Note, content: str) -> None:
        """Write raw Markdown content to a note's .md file atomically.

        Args:
            note: The note whose content should be written.
            content: The raw Markdown text to write.

        Raises:
            RepositoryError: If the file cannot be written.
        """
        file_path = self._file_path.parent / note.path
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write_text(file_path, content)
        except Exception as exc:
            raise RepositoryError(f"Failed to write note {note.id}: {exc}") from exc
