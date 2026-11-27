"""Error hierarchy shared across the Mathix core layer.

Defining a single base exception keeps error handling predictable: callers can
catch :class:`MathixError` to handle any expected application failure, while
specific subclasses let higher layers react to particular problems without
inspecting error messages.

This module belongs to the core layer and therefore must not import UI or
platform-specific modules.
"""

from __future__ import annotations


class MathixError(Exception):
    """Base class for all expected Mathix application errors.

    Raising this type (or a subclass) signals a recoverable, user-facing
    failure. Unexpected programming errors should be allowed to propagate so
    they remain visible during development instead of being masked.
    """


class LibraryError(MathixError):
    """Raised when a library root cannot be created, opened, or validated.

    This covers missing directories, invalid roots, and configuration problems
    that prevent the application from operating on a user's library.
    """


class NoteError(MathixError):
    """Raised when a note cannot be read, written, or parsed safely.

    Typical causes include missing files, permission problems, and encoding
    failures. Repositories translate low-level I/O errors into this type so the
    rest of the application can handle note failures uniformly.
    """


class BackupError(MathixError):
    """Raised when a backup operation cannot be completed.

    Backup failures must never corrupt the source library, so the backup layer
    reports problems through this exception instead of silently ignoring them.
    """
