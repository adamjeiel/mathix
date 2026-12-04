# SPDX-License-Identifier: GPL-3.0-only
"""JSON implementation of folder metadata (legacy storage).
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence
from uuid import UUID

from mathix.core.models import (
    Folder,
    OrderingMode,
)
from mathix.core.repositories.base import (
    FolderRepository,
    RepositoryError,
)
from mathix.core.repositories.json_store import JsonFileRepository
from mathix.core.repositories.serialization import (
    datetime_to_iso,
    iso_to_datetime,
    orderingmode_to_str,
    str_to_orderingmode,
    str_to_uuid,
    uuid_to_str,
)
from mathix.platform.atomic_write import atomic_write_text
from mathix.platform.paths import library_metadata_dir


class JsonFolderRepository(JsonFileRepository, FolderRepository):
    """Folder metadata stored in .mathix/folders.json."""

    def __init__(self, library_root: Path) -> None:
        super().__init__(library_root, "folders.json")

    def _folder_to_dict(self, folder: Folder) -> dict:
        return {
            "id": uuid_to_str(folder.id),
            "library_id": uuid_to_str(folder.library_id),
            "name": folder.name,
            "parent_id": uuid_to_str(folder.parent_id) if folder.parent_id else None,
            "tag_ids": [uuid_to_str(t) for t in folder.tag_ids],
            "ordering_mode": orderingmode_to_str(folder.ordering_mode),
            "manual_order": [uuid_to_str(u) for u in folder.manual_order],
            "created_at": datetime_to_iso(folder.created_at),
            "updated_at": datetime_to_iso(folder.updated_at),
        }

    def _dict_to_folder(self, d: dict) -> Folder:
        return Folder(
            id=str_to_uuid(d["id"]),
            library_id=str_to_uuid(d["library_id"]),
            name=d["name"],
            parent_id=str_to_uuid(d["parent_id"]) if d.get("parent_id") else None,
            tag_ids=tuple(str_to_uuid(t) for t in d.get("tag_ids", [])),
            ordering_mode=str_to_orderingmode(d.get("ordering_mode", "alphabetical")),
            manual_order=tuple(str_to_uuid(u) for u in d.get("manual_order", [])),
            created_at=iso_to_datetime(d["created_at"]),
            updated_at=iso_to_datetime(d["updated_at"]),
        )

    def add(self, folder: Folder) -> None:
        data = self._load()
        if any(str_to_uuid(d["id"]) == folder.id for d in data):
            raise RepositoryError(f"Folder {folder.id} already exists")
        data.append(self._folder_to_dict(folder))
        self._save(data)
        return folder

    def get(self, folder_id: UUID) -> Optional[Folder]:
        data = self._load()
        for d in data:
            if str_to_uuid(d["id"]) == folder_id:
                return self._dict_to_folder(d)
        return None

    def get_children(self, parent_id: Optional[UUID]) -> Sequence[Folder]:
        data = self._load()
        result = []
        pid_str = str(parent_id) if parent_id else None
        for d in data:
            # Ignore legacy root entry
            if d.get("id") == "__root__":
                continue
            if d.get("parent_id") == pid_str:
                result.append(self._dict_to_folder(d))
        return result

    def get_all_in_library(self, library_id: UUID) -> Sequence[Folder]:
        data = self._load()
        lib_id_str = str(library_id)
        return [self._dict_to_folder(d) for d in data if d["library_id"] == lib_id_str]

    def update(self, folder: Folder) -> None:
        data = self._load()
        for i, d in enumerate(data):
            if str_to_uuid(d["id"]) == folder.id:
                data[i] = self._folder_to_dict(folder)
                self._save(data)
                return
        raise RepositoryError(f"Folder {folder.id} not found")

    def remove(self, folder_id: UUID) -> None:
        data = self._load()
        data = [d for d in data if str_to_uuid(d["id"]) != folder_id]
        self._save(data)

    def set_ordering(
        self,
        parent_id: Optional[UUID],
        mode: OrderingMode,
        manual_order: Sequence[UUID] = (),
    ) -> None:
        # Ordering is stored on the parent folder itself.
        # If parent_id is None, the root ordering is stored in a special file
        # or as an attribute of the library metadata. For now, we store it
        # in a separate 'root_ordering.json' if parent_id is None.
        if parent_id is None:
            path = library_metadata_dir(self._get_lib_root()) / "root_ordering.json"
            data = {
                "ordering_mode": orderingmode_to_str(mode),
                "manual_order": [uuid_to_str(u) for u in manual_order],
            }
            atomic_write_text(path, json.dumps(data))
            return

        data = self._load()
        # Look for existing parent folder entry
        for d in data:
            if d["id"] == str(parent_id):
                d["ordering_mode"] = orderingmode_to_str(mode)
                d["manual_order"] = [uuid_to_str(u) for u in manual_order]
                d["updated_at"] = datetime_to_iso(datetime.now())
                self._save(data)
                return
        raise RepositoryError(f"Parent folder {parent_id} not found")

    def _get_lib_root(self) -> Path:
        # Helper to recover library root from file path
        return self._file_path.parent.parent
