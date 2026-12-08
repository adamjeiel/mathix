# SPDX-License-Identifier: GPL-3.0-only
"""Filesystem path resolution for Mathix.

This module resolves the standard application directories following the XDG
Base Directory Specification. It is intentionally pure: every function only
computes and returns a path, without creating directories or touching the
filesystem. Directory creation is delegated to ``platform.filesystem`` so that
path resolution stays side-effect free and easy to test.
"""

from __future__ import annotations

import os
from pathlib import Path

# Lowercase application directory name used under every XDG base directory.
# XDG conventions expect lowercase names, so this is kept separate from the
# human-facing application name ("Mathix").
APP_DIR_NAME = "mathix"

# Name of the hidden directory that stores per-library metadata inside a
# library root. Keeping it inside the library makes the metadata travel with
# the notes when the folder is copied or synchronized.
LIBRARY_METADATA_DIR_NAME = ".mathix"


def _xdg_dir(env_var: str, fallback: Path) -> Path:
    """Resolve an XDG base directory from an environment variable.

    Args:
        env_var: Name of the XDG environment variable to read.
        fallback: Path used when the variable is unset, empty, or relative.

    Returns:
        The absolute base directory for the given XDG variable.
    """

    # Read the environment variable. An empty value is treated as unset, as
    # required by the XDG specification, so we fall back to the default path.
    value = os.environ.get(env_var)
    if value:
        # Expand a leading "~" defensively in case a user configured the
        # variable with a home-relative path.
        candidate = Path(value).expanduser()
        # The XDG specification requires absolute paths; a relative value must
        # be ignored, so we only accept candidates that are absolute.
        if candidate.is_absolute():
            return candidate
    return fallback


def config_dir() -> Path:
    """Return the directory for global configuration files.

    Defaults to ``~/.config/mathix`` when ``XDG_CONFIG_HOME`` is not set.
    """

    # Configuration holds user preferences that should persist across sessions.
    return _xdg_dir("XDG_CONFIG_HOME", Path.home() / ".config") / APP_DIR_NAME


def data_dir() -> Path:
    """Return the directory for application data that must persist.

    Defaults to ``~/.local/share/mathix`` when ``XDG_DATA_HOME`` is not set.
    """

    # Data holds durable, non-configuration content such as default backups.
    return _xdg_dir("XDG_DATA_HOME", Path.home() / ".local" / "share") / APP_DIR_NAME


def cache_dir() -> Path:
    """Return the directory for disposable cache files.

    Defaults to ``~/.cache/mathix`` when ``XDG_CACHE_HOME`` is not set.
    """

    # Cache content may be deleted at any time without data loss.
    return _xdg_dir("XDG_CACHE_HOME", Path.home() / ".cache") / APP_DIR_NAME


def state_dir() -> Path:
    """Return the directory for runtime state such as logs.

    Defaults to ``~/.local/state/mathix`` when ``XDG_STATE_HOME`` is not set.
    """

    # State holds logs and similar files that persist but are not user data.
    return _xdg_dir("XDG_STATE_HOME", Path.home() / ".local" / "state") / APP_DIR_NAME


def logs_dir() -> Path:
    """Return the directory where log files are written."""

    # Logs live under the state directory so they survive restarts but stay
    # separate from configuration and user data.
    return state_dir() / "logs"


def default_backup_dir() -> Path:
    """Return the default directory for automatic backups: ``~/.mathix/backups``.

    Defined only here; ``platform.backup.default_backup_root`` returns this same value.
    """
    return Path.home() / ".mathix" / "backups"


def library_metadata_dir(library_root: Path) -> Path:
    """Return the metadata directory for a given library root.

    Args:
        library_root: Root directory chosen by the user for a library.

    Returns:
        The hidden ``.mathix`` directory inside the library root.
    """

    # Metadata is stored inside the library so it moves together with the notes
    # when the library folder is copied or synchronized by external tools.
    return library_root / LIBRARY_METADATA_DIR_NAME
