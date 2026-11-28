# SPDX-License-Identifier: GPL-3.0-only
"""Filesystem-based repository implementations for Mathix.

These concrete repositories persist domain objects to the filesystem using the
platform layer (atomic writes, paths, filesystem helpers). Metadata is stored
in the library's hidden `.mathix` directory as JSON files.
"""

from __future__ import annotations

import json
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
from mathix.platform.atomic_write import atomic_write_text
from mathix.platform.filesystem import ensure_dir, remove_file
from mathix.platform.paths import config_dir, library_metadata_dir


# ---------------------------------------------------------------------------
# Helper: JSON serialization for domain models
# ---------------------------------------------------------------------------


def _uuid_to_str(u: UUID) -> str:
    return str(u)


def _str_to_uuid(s: str) -> UUID:
    return UUID(s)


def _path_to_str(p: Path) -> str:
    return str(p)


def _str_to_path(s: str) -> Path:
    return Path(s)


def _datetime_to_iso(dt) -> str:
    return dt.isoformat()


def _iso_to_datetime(s: str):
    from datetime import datetime
    return datetime.fromisoformat(s)


def _tagcolor_to_str(c: TagColor) -> str:
    return c.name


def _str_to_tagcolor(s: str) -> TagColor:
    return TagColor[s]


def _orderingmode_to_str(m: OrderingMode) -> str:
    return m.value


def _str_to_orderingmode(s: str) -> OrderingMode:
    return OrderingMode(s)


# ---------------------------------------------------------------------------
# Library Repository (global registry in config dir)
# ---------------------------------------------------------------------------


class JsonLibraryRepository(LibraryRepository):
    """Library registry stored in the global config directory."""

    def __init__(self) -> None:
        # Don't capture config_dir() here; compute it dynamically in _registry_path
        pass

    @property
    def _registry_path(self) -> Path:
        from mathix.platform.paths import config_dir
        return config_dir() / "libraries.json"

    def _load_registry(self) -> dict:
        # Ensure config directory exists
        from mathix.platform.filesystem import ensure_dir
        from mathix.platform.paths import config_dir
        ensure_dir(config_dir())
        
        if not self._registry_path.exists():
            return {"libraries": [], "active_library_id": None}
        try:
            with self._registry_path.open("r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {"libraries": [], "active_library_id": None}

    def _save_registry(self, data: dict) -> None:
        from mathix.platform.filesystem import ensure_dir
        from mathix.platform.paths import config_dir
        ensure_dir(config_dir())
        content = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
        atomic_write_text(self._registry_path, content)

    def _library_to_dict(self, lib: Library) -> dict:
        return {
            "id": _uuid_to_str(lib.id),
            "name": lib.name,
            "root_path": _path_to_str(lib.root_path),
            "created_at": _datetime_to_iso(lib.created_at),
            "updated_at": _datetime_to_iso(lib.updated_at),
        }

    def _dict_to_library(self, d: dict) -> Library:
        return Library(
            id=_str_to_uuid(d["id"]),
            name=d["name"],
            root_path=_str_to_path(d["root_path"]),
            created_at=_iso_to_datetime(d["created_at"]),
            updated_at=_iso_to_datetime(d["updated_at"]),
        )

    def add(self, library: Library) -> None:
        data = self._load_registry()
        if any(_str_to_uuid(l["id"]) == library.id for l in data["libraries"]):
            raise RepositoryError(f"Library {library.id} already exists")
        # Check for duplicate path
        resolved = library.root_path.resolve()
        if any(Path(l["root_path"]).resolve() == resolved for l in data["libraries"]):
            raise RepositoryError(f"Library already registered at {library.root_path}")
        data["libraries"].append(self._library_to_dict(library))
        self._save_registry(data)

    def get(self, library_id: UUID) -> Optional[Library]:
        data = self._load_registry()
        for lib_dict in data["libraries"]:
            if _str_to_uuid(lib_dict["id"]) == library_id:
                return self._dict_to_library(lib_dict)
        return None

    def get_by_path(self, root_path: Path) -> Optional[Library]:
        data = self._load_registry()
        resolved = root_path.resolve()
        for lib_dict in data["libraries"]:
            if Path(lib_dict["root_path"]).resolve() == resolved:
                return self._dict_to_library(lib_dict)
        return None

    def list_all(self) -> Sequence[Library]:
        data = self._load_registry()
        return [self._dict_to_library(d) for d in data["libraries"]]

    def update(self, library: Library) -> None:
        data = self._load_registry()
        for i, lib_dict in enumerate(data["libraries"]):
            if _str_to_uuid(lib_dict["id"]) == library.id:
                data["libraries"][i] = self._library_to_dict(library)
                self._save_registry(data)
                return
        raise RepositoryError(f"Library {library.id} not found")

    def remove(self, library_id: UUID) -> None:
        data = self._load_registry()
        data["libraries"] = [
            d for d in data["libraries"] if _str_to_uuid(d["id"]) != library_id
        ]
        if data["active_library_id"] == str(library_id):
            data["active_library_id"] = None
        self._save_registry(data)

    def set_active(self, library_id: Optional[UUID]) -> None:
        data = self._load_registry()
        if library_id is not None:
            # Verify library exists
            if not any(_str_to_uuid(d["id"]) == library_id for d in data["libraries"]):
                raise RepositoryError(f"Library {library_id} not found")
            data["active_library_id"] = str(library_id)
        else:
            data["active_library_id"] = None
        self._save_registry(data)

    def get_active(self) -> Optional[Library]:
        data = self._load_registry()
        active_id = data.get("active_library_id")
        if active_id is None:
            return None
        return self.get(UUID(active_id))


# ---------------------------------------------------------------------------
# Per-library metadata repositories (stored in .mathix/)
# ---------------------------------------------------------------------------


class _JsonFileRepository:
    """Base class for JSON file repositories within a library's .mathix dir."""

    def __init__(self, library_root: Path, filename: str) -> None:
        self._file_path = library_metadata_dir(library_root) / filename
        ensure_dir(self._file_path.parent)

    def _load(self) -> list:
        if not self._file_path.exists():
            return []
        try:
            with self._file_path.open("r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []

    def _save(self, data: list) -> None:
        content = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
        atomic_write_text(self._file_path, content)


class JsonFolderRepository(_JsonFileRepository, FolderRepository):
    """Folder metadata stored in .mathix/folders.json."""

    def __init__(self, library_root: Path) -> None:
        super().__init__(library_root, "folders.json")

    def _folder_to_dict(self, folder: Folder) -> dict:
        return {
            "id": _uuid_to_str(folder.id),
            "library_id": _uuid_to_str(folder.library_id),
            "name": folder.name,
            "parent_id": _uuid_to_str(folder.parent_id) if folder.parent_id else None,
            "tag_ids": [_uuid_to_str(t) for t in folder.tag_ids],
            "ordering_mode": _orderingmode_to_str(folder.ordering_mode),
            "manual_order": [_uuid_to_str(u) for u in folder.manual_order],
            "created_at": _datetime_to_iso(folder.created_at),
            "updated_at": _datetime_to_iso(folder.updated_at),
        }

    def _dict_to_folder(self, d: dict) -> Folder:
        return Folder(
            id=_str_to_uuid(d["id"]),
            library_id=_str_to_uuid(d["library_id"]),
            name=d["name"],
            parent_id=_str_to_uuid(d["parent_id"]) if d.get("parent_id") else None,
            tag_ids=tuple(_str_to_uuid(t) for t in d.get("tag_ids", [])),
            ordering_mode=_str_to_orderingmode(d.get("ordering_mode", "alphabetical")),
            manual_order=tuple(_str_to_uuid(u) for u in d.get("manual_order", [])),
            created_at=_iso_to_datetime(d["created_at"]),
            updated_at=_iso_to_datetime(d["updated_at"]),
        )

    def add(self, folder: Folder) -> None:
        data = self._load()
        if any(_str_to_uuid(d["id"]) == folder.id for d in data):
            raise RepositoryError(f"Folder {folder.id} already exists")
        data.append(self._folder_to_dict(folder))
        self._save(data)
        return folder

    def get(self, folder_id: UUID) -> Optional[Folder]:
        data = self._load()
        for d in data:
            if _str_to_uuid(d["id"]) == folder_id:
                return self._dict_to_folder(d)
        return None

    def get_children(self, parent_id: Optional[UUID]) -> Sequence[Folder]:
        data = self._load()
        result = []
        for d in data:
            pid = _str_to_uuid(d["parent_id"]) if d.get("parent_id") else None
            if pid == parent_id:
                result.append(self._dict_to_folder(d))
        return result

    def get_all_in_library(self, library_id: UUID) -> Sequence[Folder]:
        data = self._load()
        lib_id_str = str(library_id)
        return [self._dict_to_folder(d) for d in data if d["library_id"] == lib_id_str]

    def update(self, folder: Folder) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if _str_to_uuid(d["id"]) == folder.id:
                data[i] = self._folder_to_dict(folder)
                self._save(data)
                return
        raise RepositoryError(f"Folder {folder.id} not found")

    def remove(self, folder_id: UUID) -> None:
        data = self._load()
        data = [d for d in data if _str_to_uuid(d["id"]) != folder_id]
        self._save(data)

    def set_ordering(
        self,
        parent_id: Optional[UUID],
        mode: OrderingMode,
        manual_order: Sequence[UUID] = (),
    ) -> None:
        # Ordering is stored on the parent folder itself.
        # We need to find and update the folder with ID == parent_id.
        # For root-level ordering (parent_id is None), we use a virtual root entry.
        data = self._load()
        target_id_str = str(parent_id) if parent_id else "__root__"
        
        # Look for existing parent folder entry
        for d in data:
            if d["id"] == target_id_str:
                d["ordering_mode"] = _orderingmode_to_str(mode)
                d["manual_order"] = [_uuid_to_str(u) for u in manual_order]
                from datetime import datetime
                d["updated_at"] = _datetime_to_iso(datetime.now())
                self._save(data)
                return
        
        # If parent_id is not None, the parent folder should exist in data
        if parent_id is not None:
            raise RepositoryError(f"Parent folder {parent_id} not found")
        else:
            # For root ordering, create a virtual root entry
            from datetime import datetime
            root_entry = {
                "id": "__root__",
                "library_id": "",
                "name": "",
                "parent_id": None,
                "tag_ids": [],
                "ordering_mode": _orderingmode_to_str(mode),
                "manual_order": [_uuid_to_str(u) for u in manual_order],
                "created_at": _datetime_to_iso(datetime.now()),
                "updated_at": _datetime_to_iso(datetime.now()),
            }
            data.append(root_entry)
            self._save(data)


class JsonNoteRepository(_JsonFileRepository, NoteRepository):
    """Note metadata stored in .mathix/notes.json."""

    def __init__(self, library_root: Path) -> None:
        super().__init__(library_root, "notes.json")

    def _note_to_dict(self, note: Note) -> dict:
        return {
            "id": _uuid_to_str(note.id),
            "library_id": _uuid_to_str(note.library_id),
            "folder_id": _uuid_to_str(note.folder_id) if note.folder_id else None,
            "title": note.title,
            "path": _path_to_str(note.path),
            "created_at": _datetime_to_iso(note.created_at),
            "updated_at": _datetime_to_iso(note.updated_at),
            "is_favorite": note.is_favorite,
        }

    def _dict_to_note(self, d: dict) -> Note:
        return Note(
            id=_str_to_uuid(d["id"]),
            library_id=_str_to_uuid(d["library_id"]),
            folder_id=_str_to_uuid(d["folder_id"]) if d.get("folder_id") else None,
            title=d["title"],
            path=_str_to_path(d["path"]),
            created_at=_iso_to_datetime(d["created_at"]),
            updated_at=_iso_to_datetime(d["updated_at"]),
            is_favorite=d.get("is_favorite", False),
        )

    def add(self, note: Note) -> None:
        data = self._load()
        if any(_str_to_uuid(d["id"]) == note.id for d in data):
            raise RepositoryError(f"Note {note.id} already exists")
        data.append(self._note_to_dict(note))
        self._save(data)

    def get(self, note_id: UUID) -> Optional[Note]:
        data = self._load()
        for d in data:
            if _str_to_uuid(d["id"]) == note_id:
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
        return [
            self._dict_to_note(d)
            for d in data
            if (d.get("folder_id") == fid_str)
        ]

    def update(self, note: Note) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if _str_to_uuid(d["id"]) == note.id:
                data[i] = self._note_to_dict(note)
                self._save(data)
                return
        raise RepositoryError(f"Note {note.id} not found")

    def remove(self, note_id: UUID) -> None:
        data = self._load()
        data = [d for d in data if _str_to_uuid(d["id"]) != note_id]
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


class JsonTagRepository(_JsonFileRepository, TagRepository):
    """Tag definitions stored in .mathix/tags.json."""

    def __init__(self, library_root: Path) -> None:
        super().__init__(library_root, "tags.json")

    def _tag_to_dict(self, tag: Tag) -> dict:
        return {
            "id": _uuid_to_str(tag.id),
            "name": tag.name,
            "color": _tagcolor_to_str(tag.color),
        }

    def _dict_to_tag(self, d: dict) -> Tag:
        return Tag(
            id=_str_to_uuid(d["id"]),
            name=d["name"],
            color=_str_to_tagcolor(d.get("color", "NONE")),
        )

    def add(self, tag: Tag) -> None:
        data = self._load()
        if any(_str_to_uuid(d["id"]) == tag.id for d in data):
            raise RepositoryError(f"Tag {tag.id} already exists")
        data.append(self._tag_to_dict(tag))
        self._save(data)

    def get(self, tag_id: UUID) -> Optional[Tag]:
        data = self._load()
        for d in data:
            if _str_to_uuid(d["id"]) == tag_id:
                return self._dict_to_tag(d)
        return None

    def get_by_name(self, library_id: UUID, name: str) -> Optional[Tag]:
        # Tags are per-library in this implementation
        data = self._load()
        for d in data:
            if d["name"] == name:
                return self._dict_to_tag(d)
        return None

    def list_all(self, library_id: UUID) -> Sequence[Tag]:
        data = self._load()
        return [self._dict_to_tag(d) for d in data]

    def update(self, tag: Tag) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if _str_to_uuid(d["id"]) == tag.id:
                data[i] = self._tag_to_dict(tag)
                self._save(data)
                return
        raise RepositoryError(f"Tag {tag.id} not found")

    def remove(self, tag_id: UUID) -> None:
        data = self._load()
        data = [d for d in data if _str_to_uuid(d["id"]) != tag_id]
        self._save(data)