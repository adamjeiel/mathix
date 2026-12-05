# SPDX-License-Identifier: GPL-3.0-only
"""Application services for the Mathix core domain.

Services coordinate domain models and repositories to implement use cases such
as library management. They contain
business rules but must not depend on the UI or on platform-specific modules."""

from __future__ import annotations

from mathix.core.services.errors import ServiceError
from mathix.core.services.library_service import LibraryService

__all__ = ["LibraryService", "ServiceError"]
