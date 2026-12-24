# SPDX-License-Identifier: GPL-3.0-only
"""Platform layer for Mathix.

This package isolates every operating-system-specific concern: filesystem
access, path resolution, atomic writes, backups, and logging. Keeping these
operations here lets the rest of the application stay portable and testable.
"""
