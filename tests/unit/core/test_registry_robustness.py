# SPDX-License-Identifier: GPL-3.0-only
"""A damaged libraries.json must not crash Mathix or be silently lost (audit 3.2)."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

import pytest

from mathix.core.repositories import JsonLibraryRepository


def _entry(root: Path, name: str = "Notes") -> dict[str, str]:
    return {
        "id": str(uuid4()),
        "name": name,
        "root_path": str(root),
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    }


def test_corrupt_file_is_kept_aside_and_the_registry_starts_empty(tmp_path: Path) -> None:
    registry = tmp_path / "libraries.json"
    registry.write_text("{ broken", encoding="utf-8")
    repo = JsonLibraryRepository(registry)

    assert repo.list_all() == []
    assert repo.get_active() is None
    aside = list(tmp_path.glob("libraries.json.corrupt-*"))
    assert len(aside) == 1
    assert aside[0].read_text(encoding="utf-8") == "{ broken"


@pytest.mark.parametrize("content", ["[]", "42", "null", '{"libraries": 5}'])
def test_wrong_shape_does_not_raise(tmp_path: Path, content: str) -> None:
    registry = tmp_path / "libraries.json"
    registry.write_text(content, encoding="utf-8")
    repo = JsonLibraryRepository(registry)
    assert repo.list_all() == []
    assert repo.get_active() is None


def test_malformed_entries_are_skipped_and_good_ones_kept(tmp_path: Path) -> None:
    good = _entry(tmp_path / "good", "Good")
    registry = tmp_path / "libraries.json"
    registry.write_text(
        json.dumps(
            {
                "libraries": [{"id": "not-a-uuid"}, "text", good, {"name": "no id"}],
                "active_library_id": None,
            }
        ),
        encoding="utf-8",
    )
    names = [library.name for library in JsonLibraryRepository(registry).list_all()]
    assert names == ["Good"]


@pytest.mark.parametrize("active", ["not-a-uuid", 123, "", str(uuid4())])
def test_invalid_active_id_gives_no_active_library(tmp_path: Path, active: object) -> None:
    registry = tmp_path / "libraries.json"
    registry.write_text(
        json.dumps({"libraries": [_entry(tmp_path / "a")], "active_library_id": active}),
        encoding="utf-8",
    )
    assert JsonLibraryRepository(registry).get_active() is None
