# SPDX-License-Identifier: GPL-3.0-only
"""Conversions between domain values and JSON-friendly text.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from uuid import UUID

from mathix.core.models import (
    OrderingMode,
    TagColor,
)


def uuid_to_str(u: UUID) -> str:
    return str(u)


def str_to_uuid(s: str) -> UUID:
    return UUID(s)


def path_to_str(p: Path) -> str:
    return str(p)


def str_to_path(s: str) -> Path:
    return Path(s)


def datetime_to_iso(dt) -> str:
    return dt.isoformat()


def iso_to_datetime(s: str):
    return datetime.fromisoformat(s)


def tagcolor_to_str(c: TagColor) -> str:
    return c.name


def str_to_tagcolor(s: str) -> TagColor:
    return TagColor[s]


def orderingmode_to_str(m: OrderingMode) -> str:
    return m.value


def str_to_orderingmode(s: str) -> OrderingMode:
    return OrderingMode(s)
