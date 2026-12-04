# SPDX-License-Identifier: GPL-3.0-only
"""JSON implementation of tags.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence
from uuid import UUID

from mathix.core.models import (
    Tag,
)
from mathix.core.repositories.base import (
    RepositoryError,
    TagRepository,
)
from mathix.core.repositories.json_store import JsonFileRepository
from mathix.core.repositories.serialization import (
    str_to_tagcolor,
    str_to_uuid,
    tagcolor_to_str,
    uuid_to_str,
)


class JsonTagRepository(JsonFileRepository, TagRepository):
    """Tag definitions stored in .mathix/tags.json."""

    def __init__(self, library_root: Path) -> None:
        super().__init__(library_root, "tags.json")

    def _tag_to_dict(self, tag: Tag) -> dict:
        return {
            "id": uuid_to_str(tag.id),
            "name": tag.name,
            "color": tagcolor_to_str(tag.color),
        }

    def _dict_to_tag(self, d: dict) -> Tag:
        return Tag(
            id=str_to_uuid(d["id"]),
            name=d["name"],
            color=str_to_tagcolor(d.get("color", "NONE")),
        )

    def add(self, tag: Tag) -> None:
        data = self._load()
        if any(str_to_uuid(d["id"]) == tag.id for d in data):
            raise RepositoryError(f"Tag {tag.id} already exists")
        data.append(self._tag_to_dict(tag))
        self._save(data)

    def get(self, tag_id: UUID) -> Optional[Tag]:
        data = self._load()
        for d in data:
            if str_to_uuid(d["id"]) == tag_id:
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
            if str_to_uuid(d["id"]) == tag.id:
                data[i] = self._tag_to_dict(tag)
                self._save(data)
                return
        raise RepositoryError(f"Tag {tag.id} not found")

    def remove(self, tag_id: UUID) -> None:
        data = self._load()
        data = [d for d in data if str_to_uuid(d["id"]) != tag_id]
        self._save(data)
