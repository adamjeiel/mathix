# SPDX-License-Identifier: GPL-3.0-only
"""Foundation tests for the Mathix package bootstrap.

These tests validate only the pieces that exist at the foundation stage: the
package metadata and the bootstrap entry point. They intentionally avoid the
GUI stack so they can run in a minimal environment without PySide6 installed.
"""

from __future__ import annotations

# Import the package under test and its bootstrap entry point so both can be
# exercised without starting a Qt event loop.
import mathix
from mathix.app import main


def test_package_exposes_version() -> None:
    """The package must expose a non-empty semantic version string."""
    # A version is required by packaging tools and runtime diagnostics, so this
    # foundation test asserts it is present and shaped like ``X.Y.Z``.
    assert isinstance(mathix.__version__, str)
    assert mathix.__version__.count(".") == 2


def test_bootstrap_returns_success() -> None:
    """The headless entry point must return exit code ``0`` (it never opens a window)."""
    assert main(headless=True) == 0
