# SPDX-License-Identifier: GPL-3.0-only
"""Logging configuration for Mathix.

This module provides a thin wrapper around the standard library ``logging``
package. It configures a file handler with rotation (by size) and an optional
console handler. The goal is to keep logging setup in one place so the rest of
the application can just call ``get_logger(__name__)``.

No external dependencies are used; everything relies on ``logging`` and
``logging.handlers`` from the standard library.
"""

from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path

from mathix.platform.paths import logs_dir

# Default log format: timestamp, level, logger name, message.
_DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Default rotation: 5 MB per file, keep 3 backups.
_DEFAULT_MAX_BYTES = 5 * 1024 * 1024
_DEFAULT_BACKUP_COUNT = 3

# Module-level flag to avoid configuring twice.
_configured = False


def reset_logging_for_testing() -> None:
    """Reset the logging configuration flag (for testing only)."""
    global _configured  # noqa: PLW0603 - simple module-level flag
    _configured = False
    # Also remove all handlers from root logger
    root = logging.getLogger()
    for handler in root.handlers[:]:
        handler.close()
        root.removeHandler(handler)


def configure_logging(
    *,
    level: int = logging.INFO,
    log_dir: Path | None = None,
    console: bool = True,
    max_bytes: int = _DEFAULT_MAX_BYTES,
    backup_count: int = _DEFAULT_BACKUP_COUNT,
) -> None:
    """Configure the root logger for the application.

    This function is idempotent: calling it multiple times has no additional
    effect. It should be called once during application startup.

    Args:
        level: Minimum log level to record (default: INFO).
        log_dir: Directory where log files are stored. Defaults to
            ``platform.paths.logs_dir()``.
        console: Whether to also log to stderr (default: True).
        max_bytes: Maximum size of a single log file before rotation.
        backup_count: Number of rotated files to keep.
    """

    global _configured  # noqa: PLW0603 - simple module-level flag
    if _configured:
        return

    # Resolve the log directory and ensure it exists.
    target_dir = log_dir or logs_dir()
    target_dir.mkdir(parents=True, exist_ok=True)

    # Root logger configuration.
    root = logging.getLogger()
    root.setLevel(level)

    # File handler with rotation.
    log_file = target_dir / "mathix.log"
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setFormatter(logging.Formatter(_DEFAULT_FORMAT, _DATE_FORMAT))
    root.addHandler(file_handler)

    # Optional console handler for development visibility.
    if console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(_DEFAULT_FORMAT, _DATE_FORMAT))
        root.addHandler(console_handler)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a logger for the given module name.

    Args:
        name: Typically ``__name__`` of the calling module.

    Returns:
        A ``logging.Logger`` instance.
    """

    # Ensure logging is configured with sensible defaults if the caller forgot.
    if not _configured:
        configure_logging()
    return logging.getLogger(name)
