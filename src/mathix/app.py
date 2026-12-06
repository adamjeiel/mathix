# SPDX-License-Identifier: GPL-3.0-only
"""Application bootstrap for Mathix.

Initializes the PySide6 application, applies the universal Gruvbox theme and Helvetica
font, and launches the MainWindow while supporting headless CLI operation for testing
and diagnostics.
"""

from __future__ import annotations

import os
import sys

from mathix import __app_name__, __status__, __version__
from mathix.i18n import resolve_language, set_language
from mathix.platform.config import load_settings


def prefer_system_dialogs() -> None:
    """Ask Qt to use the desktop's own file dialogs (through the XDG portal) on Linux.

    Without this, Qt may draw its own generic file chooser, which looks different
    from the rest of the system. If the portal is not available Qt quietly falls
    back to its own dialog, and a value already set by the user is never replaced.
    Must run before the ``QApplication`` is created.
    """
    if sys.platform.startswith("linux"):
        os.environ.setdefault("QT_QPA_PLATFORMTHEME", "xdgdesktopportal")


def main(headless: bool = False, argv: list[str] | None = None) -> int:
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

        from mathix.ui.resources.icons import app_icon  # noqa: PLC0415
        from mathix.ui.themes.gruvbox import apply_gruvbox_theme  # noqa: PLC0415
        from mathix.ui.translations import install_qt_translations  # noqa: PLC0415
        from mathix.ui.windows import MainWindow  # noqa: PLC0415

        # The language is chosen before any window exists, so every text is built in it.
        language = set_language(resolve_language(load_settings().language))

        prefer_system_dialogs()
        app = QApplication.instance()
        if app is None:
            app = QApplication(args)
        install_qt_translations(app, language)

        # Apply Gruvbox theme and Helvetica font across the application
        apply_gruvbox_theme(app)
        QApplication.setApplicationName("Mathix")
        QApplication.setDesktopFileName("mathix")  # lets the desktop match window and launcher
        QApplication.setWindowIcon(app_icon())

        # Create and show main window
        window = MainWindow()
        window.show()

        return int(app.exec())
    except ImportError as exc:
        # Show the REAL cause: any broken import used to be reported as
        # "PySide6 is not available", which hid the actual bug.
        print(f"Could not import the GUI ({exc}); falling back to headless mode.")
        return 0
    except Exception as exc:
        print(f"Failed to start GUI: {exc}", file=sys.stderr)
        return 1
