# SPDX-License-Identifier: GPL-3.0-only
"""Filesystem path resolution for Mathix.

This module resolves the standard application directories: the XDG Base Directory
Specification on Linux, and ``%APPDATA%`` / ``%LOCALAPPDATA%`` on Windows. It is
intentionally pure: every function only
computes and returns a path, without creating directories or touching the
filesystem. Directory creation is delegated to ``platform.filesystem`` so that
path resolution stays side-effect free and easy to test.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Lowercase application directory name used under every XDG base directory.
# XDG conventions expect lowercase names, so this is kept separate from the
# human-facing application name ("Mathix").
APP_DIR_NAME = "mathix"

# Name of the hidden directory that stores per-library metadata inside a
# library root. Keeping it inside the library makes the metadata travel with
# the notes when the folder is copied or synchronized.
LIBRARY_METADATA_DIR_NAME = ".mathix"


def _is_windows() -> bool:
    """True on Windows (a function so tests can switch it)."""
    return sys.platform == "win32"


def _windows_dir(env_var: str, fallback: Path) -> Path:
    """A Windows known folder (``APPDATA`` or ``LOCALAPPDATA``), or ``fallback`` if unset."""
    value = os.environ.get(env_var)
    if value and Path(value).is_absolute():
        return Path(value)
    return fallback


def _base_dir(xdg_var: str, xdg_fallback: Path, windows_var: str, windows_fallback: Path) -> Path:
    """The base folder for one kind of file on the running system.

    An explicit XDG variable always wins (so tests and portable setups can redirect
    everything). Without one, Windows uses its own folders and Linux the XDG defaults.
    """
    explicit = os.environ.get(xdg_var)
    if _is_windows() and not (explicit and Path(explicit).expanduser().is_absolute()):
        return _windows_dir(windows_var, windows_fallback)
    return _xdg_dir(xdg_var, xdg_fallback)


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

    Defaults to ``~/.config/mathix`` on Linux (``XDG_CONFIG_HOME``) and to
    ``%APPDATA%\\mathix`` on Windows.
    """

    # Configuration holds user preferences that should persist across sessions.
    return (
        _base_dir(
            "XDG_CONFIG_HOME",
            Path.home() / ".config",
            "APPDATA",
            Path.home() / "AppData" / "Roaming",
        )
        / APP_DIR_NAME
    )


def data_dir() -> Path:
    """Return the directory for application data that must persist.

    Defaults to ``~/.local/share/mathix`` on Linux (``XDG_DATA_HOME``) and to
    ``%LOCALAPPDATA%\\mathix`` on Windows.
    """

    # Data holds durable, non-configuration content such as default backups.
    return (
        _base_dir(
            "XDG_DATA_HOME",
            Path.home() / ".local" / "share",
            "LOCALAPPDATA",
            Path.home() / "AppData" / "Local",
        )
        / APP_DIR_NAME
    )


def cache_dir() -> Path:
    """Return the directory for disposable cache files.

    Defaults to ``~/.cache/mathix`` on Linux (``XDG_CACHE_HOME``) and to
    ``%LOCALAPPDATA%\\mathix\\cache`` on Windows.
    """

    # Cache content may be deleted at any time without data loss.
    if _is_windows() and not os.environ.get("XDG_CACHE_HOME"):
        return data_dir() / "cache"
    return _xdg_dir("XDG_CACHE_HOME", Path.home() / ".cache") / APP_DIR_NAME


def state_dir() -> Path:
    """Return the directory for runtime state such as logs.

    Defaults to ``~/.local/state/mathix`` on Linux (``XDG_STATE_HOME``) and to
    ``%LOCALAPPDATA%\\mathix\\state`` on Windows.
    """

    # State holds logs and similar files that persist but are not user data.
    if _is_windows() and not os.environ.get("XDG_STATE_HOME"):
        return data_dir() / "state"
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
