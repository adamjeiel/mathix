# SPDX-License-Identifier: GPL-3.0-only
"""Application bootstrap for Mathix.

Initializes the PySide6 application, applies the universal Gruvbox theme and Helvetica
font, and launches the MainWindow while supporting headless CLI operation for testing
and diagnostics.
"""

from __future__ import annotations

import sys
from typing import Optional

from mathix import __app_name__, __status__, __version__


def main(headless: bool = False, argv: Optional[list[str]] = None) -> int:
    """Run the Mathix application bootstrap and return an exit code.

    Args:
        headless: If True, skip GUI creation and run in CLI/status mode.
        argv: Optional command-line arguments.

    Returns:
        ``0`` when execution completes successfully.
    """
    args = argv if argv is not None else sys.argv

    # Report development stage to terminal
    print(f"{__app_name__} {__version__} (development status: {__status__})")

    if headless or "--headless" in args:
        print("Running in headless/CLI mode (GUI not started).")
        return 0

    try:
        # Lazy imports on purpose: headless mode must work without PySide6.
        from PySide6.QtWidgets import QApplication  # noqa: PLC0415

        from mathix.ui.themes import apply_gruvbox_theme  # noqa: PLC0415
        from mathix.ui.windows import MainWindow  # noqa: PLC0415

        app = QApplication.instance()
        if app is None:
            app = QApplication(args)

        # Apply Gruvbox theme and Helvetica font across the application
        apply_gruvbox_theme(app)

        # Create and show main window
        window = MainWindow()
        window.show()

        return app.exec()
    except ImportError as exc:
        # Show the REAL cause: any broken import used to be reported as
        # "PySide6 is not available", which hid the actual bug.
        print(f"Could not import the GUI ({exc}); falling back to headless mode.")
        return 0
    except Exception as exc:
        print(f"Failed to start GUI: {exc}", file=sys.stderr)
        return 1
