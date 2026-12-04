# SPDX-License-Identifier: GPL-3.0-only
"""Errors raised by the services.
"""

from __future__ import annotations


class ServiceError(Exception):
    """Base exception for service-layer failures."""
