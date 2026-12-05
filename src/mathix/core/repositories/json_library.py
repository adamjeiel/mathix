# SPDX-License-Identifier: GPL-3.0-only
"""JSON implementation of the library registry (legacy storage, see docs/decisions/0001)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from uuid import UUID

from mathix.core.models import (
    Library,
)
from mathix.core.repositories.base import (
    LibraryRepository,
    RepositoryError,
)
from mathix.core.repositories.serialization import (
    datetime_to_iso,
    iso_to_datetime,
    path_to_str,
    str_to_path,
    str_to_uuid,
    uuid_to_str,
)
from mathix.platform.atomic_write import atomic_write_text
from mathix.platform.filesystem import ensure_dir
from mathix.platform.paths import config_dir


class JsonLibraryRepository(LibraryRepository):
    """Library registry stored in the global config directory."""

    def __init__(self, registry_path: Path | None = None) -> None:
        self._registry_path = registry_path or (config_dir() / "libraries.json")

    def _load_registry(self) -> dict[str, Any]:
        # Repository does not create directories until a write operation occurs
        if not self._registry_path.exists():
            return {"libraries": [], "active_library_id": None}
        try:
            with self._registry_path.open("r", encoding="utf-8") as f:
                registry: dict[str, Any] = json.load(f)
                return registry
        except (json.JSONDecodeError, OSError):
            return {"libraries": [], "active_library_id": None}

    def _save_registry(self, data: dict) -> None:
        ensure_dir(self._registry_path.parent)
        content = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
        atomic_write_text(self._registry_path, content)

    def _library_to_dict(self, lib: Library) -> dict:
        return {
            "id": uuid_to_str(lib.id),
            "name": lib.name,
            "root_path": path_to_str(lib.root_path),
            "created_at": datetime_to_iso(lib.created_at),
            "updated_at": datetime_to_iso(lib.updated_at),
        }

    def _dict_to_library(self, d: dict) -> Library:
        return Library(
            id=str_to_uuid(d["id"]),
            name=d["name"],
            root_path=str_to_path(d["root_path"]),
            created_at=iso_to_datetime(d["created_at"]),
            updated_at=iso_to_datetime(d["updated_at"]),
        )

    def add(self, library: Library) -> None:
        data = self._load_registry()
        if any(str_to_uuid(lib_dict["id"]) == library.id for lib_dict in data["libraries"]):
            raise RepositoryError(f"Library {library.id} already exists")
        # Check for duplicate path
        resolved = library.root_path.resolve()
        if any(Path(lib_dict["root_path"]).resolve() == resolved for lib_dict in data["libraries"]):
            raise RepositoryError(f"Library already registered at {library.root_path}")
        data["libraries"].append(self._library_to_dict(library))
        self._save_registry(data)

    def get(self, library_id: UUID) -> Library | None:
        data = self._load_registry()
        for lib_dict in data["libraries"]:
            if str_to_uuid(lib_dict["id"]) == library_id:
                return self._dict_to_library(lib_dict)
        return None

    def get_by_path(self, root_path: Path) -> Library | None:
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
            if str_to_uuid(lib_dict["id"]) == library.id:
                data["libraries"][i] = self._library_to_dict(library)
                self._save_registry(data)
                return
        raise RepositoryError(f"Library {library.id} not found")

    def remove(self, library_id: UUID) -> None:
        data = self._load_registry()
        data["libraries"] = [d for d in data["libraries"] if str_to_uuid(d["id"]) != library_id]
        if data["active_library_id"] == str(library_id):
            data["active_library_id"] = None
        self._save_registry(data)

    def set_active(self, library_id: UUID | None) -> None:
        data = self._load_registry()
        if library_id is not None:
            # Verify library exists
            if not any(str_to_uuid(d["id"]) == library_id for d in data["libraries"]):
                raise RepositoryError(f"Library {library_id} not found")
            data["active_library_id"] = str(library_id)
        else:
            data["active_library_id"] = None
        self._save_registry(data)

    def get_active(self) -> Library | None:
        data = self._load_registry()
        active_id = data.get("active_library_id")
        if active_id is None:
            return None
        return self.get(UUID(active_id))
