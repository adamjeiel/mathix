# SPDX-License-Identifier: GPL-3.0-only
"""Conversions between domain values and JSON-friendly text."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from uuid import UUID


def uuid_to_str(u: UUID) -> str:
    return str(u)


def str_to_uuid(s: str) -> UUID:
    return UUID(s)


def path_to_str(p: Path) -> str:
    return str(p)


def str_to_path(s: str) -> Path:
    return Path(s)


def datetime_to_iso(dt: datetime) -> str:
    return dt.isoformat()


def iso_to_datetime(s: str) -> datetime:
    return datetime.fromisoformat(s)
