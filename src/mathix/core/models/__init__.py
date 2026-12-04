# SPDX-License-Identifier: GPL-3.0-only
"""Domain models for Mathix.

This module defines the pure data structures that represent the core concepts
of the application: libraries, folders, notes, and tags. Models are intentionally
free of I/O, UI, or business logic so they can be created, compared, and tested
cheaply in isolation. All persistence concerns live in the repository layer."""

from __future__ import annotations

from mathix.core.models.enums import OrderingMode, TagColor
from mathix.core.models.folder import Folder
from mathix.core.models.library import Library
from mathix.core.models.note import Note
from mathix.core.models.tag import Tag

__all__ = ["Folder", "Library", "Note", "OrderingMode", "Tag", "TagColor"]
