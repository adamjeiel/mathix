# SPDX-License-Identifier: GPL-3.0-only
"""Module execution entry point for ``python -m mathix``.

This module keeps the command-line bootstrap intentionally thin. It only
delegates to :func:`mathix.app.main`, so the real startup logic stays in a
single, testable location instead of being duplicated across entry points.
"""

from __future__ import annotations

# Import the shared bootstrap function once, at module load. The console-script
# entry point declared in ``pyproject.toml`` also resolves to this name, so the
# same callable serves both ``python -m mathix`` and the ``mathix`` command.
from mathix.app import main

# Standard Python guard: execute the bootstrap only when this module is run
# directly (for example via ``python -m mathix``), never when it is imported.
if __name__ == "__main__":
    # Delegate control to the shared bootstrap and propagate its exit status to
    # the shell so failures remain observable to callers and automation.
    raise SystemExit(main())
