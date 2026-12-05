# SPDX-License-Identifier: GPL-3.0-only
"""Shared pytest setup: keep every test away from the real user directories.

Without this, importing modules that log (or tests that touch settings) would
write into the developer's real ``~/.config`` and ``~/.local/state``. Here the
XDG variables and ``HOME`` point to a throwaway folder for the whole session.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

_SANDBOX: str | None = None
_SUBDIRS = {
    "XDG_CONFIG_HOME": ".config",
    "XDG_DATA_HOME": "share",
    "XDG_STATE_HOME": "state",
    "XDG_CACHE_HOME": "cache",
}


def pytest_configure(config: object) -> None:
    """Redirect home and XDG directories to a temporary sandbox."""
    global _SANDBOX  # noqa: PLW0603 - session-wide handle, cleaned in pytest_unconfigure
    _SANDBOX = tempfile.mkdtemp(prefix="mathix_pytest_home_")
    os.environ["HOME"] = _SANDBOX
    for var, sub in _SUBDIRS.items():
        os.environ[var] = str(Path(_SANDBOX) / sub)


def pytest_unconfigure(config: object) -> None:
    """Remove the sandbox created by ``pytest_configure``."""
    if _SANDBOX:
        shutil.rmtree(_SANDBOX, ignore_errors=True)
