# SPDX-License-Identifier: GPL-3.0-only
"""The Tag model.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from mathix.core.models.enums import TagColor


@dataclass(frozen=True, slots=True)
class Tag:
    """A label that can be attached to folders for color coding.

    Tags are identified by a stable UUID so they can be renamed without
    breaking associations. The color determines the folder's visual accent.
    """

    id: uuid.UUID
    name: str
    color: TagColor = TagColor.NONE

    @staticmethod
    def create(name: str, color: TagColor = TagColor.NONE) -> Tag:
        """Factory for a new tag with a generated UUID."""
        return Tag(id=uuid.uuid4(), name=name, color=color)
