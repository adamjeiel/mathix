# SPDX-License-Identifier: GPL-3.0-only
"""Mathix package initialization.

This module exposes package-level metadata so that other modules, packaging
tools, and runtime diagnostics can identify the application without importing
the full GUI stack. Keeping the metadata here avoids duplicated literals and
gives future agents a single place to update the version.
"""

from __future__ import annotations

# Single source of truth for the package version. Both runtime code and tooling
# read this value, so changing the version in one place keeps them consistent.
__version__ = "1.1.0"

# Human-readable application name reused by window titles and logging output.
__app_name__ = "Mathix"

# Explicit development-stage marker. The bootstrap entry point reports this so
# that users and agents are never led to believe unfinished features exist.
__status__ = "mvp"
