# SPDX-License-Identifier: GPL-3.0-only
"""Application bootstrap for Mathix.

Initializes the PySide6 application, applies the universal Gruvbox theme and Helvetica
font, and launches the MainWindow while supporting headless CLI operation for testing
and diagnostics.
"""

from __future__ import annotations

import os
import sys
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING, Any

from mathix import __app_name__, __status__, __version__
from mathix.i18n import resolve_language, set_language, tr
from mathix.platform.cli_args import note_argument
from mathix.platform.config import load_settings
from mathix.platform.desktop_entry import ICON_SIZES, install_launcher, uninstall_launcher
from mathix.platform.instance_lock import InstanceLock
from mathix.platform.logging import get_logger
from mathix.platform.paths import config_dir

if TYPE_CHECKING:  # Qt is imported lazily: headless mode must work without it
    from PySide6.QtWidgets import QApplication

    from mathix.ui.themes.manager import ThemeManager


def prefer_system_dialogs() -> None:
    """Ask Qt to use the desktop's own file dialogs (through the XDG portal) on Linux.

    Without this, Qt may draw its own generic file chooser, which looks different
    from the rest of the system. If the portal is not available Qt quietly falls
    back to its own dialog, and a value already set by the user is never replaced.
    Must run before the ``QApplication`` is created.
    """
    if sys.platform.startswith("linux"):
        os.environ.setdefault("QT_QPA_PLATFORMTHEME", "xdgdesktopportal")


HELP_TEXT = """Usage: mathix [option] [note.md]

  note.md              open this Markdown note at start

  --version            print the version and exit
  --install-desktop    add Mathix to the application menu (this user only)
  --uninstall-desktop  remove it from the application menu
  --headless           start without a window (diagnostics)
  --help               show this help
"""


def _icon_files() -> dict[int, Path]:
    """The icon images shipped inside the package, by pixel size."""
    folder = resources.files("mathix.ui.resources").joinpath("icons")
    files = {}
    for size in ICON_SIZES:
        image = folder.joinpath(f"mathix-{size}.png")
        if image.is_file():
            files[size] = Path(str(image))
    return files


def _run_launcher_option(args: list[str]) -> int | None:
    """Handle ``--install-desktop`` and ``--uninstall-desktop`` (Linux only)."""
    installing = "--install-desktop" in args
    if not installing and "--uninstall-desktop" not in args:
        return None
    if not sys.platform.startswith("linux"):
        print("The application menu entry is a Linux feature; the Windows installer adds its own.")
        return 1
    if installing:
        command = [sys.executable, "-m", "mathix"]
        try:
            written = install_launcher(command, _icon_files())
        except OSError as exc:
            print(f"Could not install the launcher: {exc}", file=sys.stderr)
            return 1
        print("Mathix was added to the application menu:")
        for path in written:
            print(f"  {path}")
        return 0
    removed = uninstall_launcher(ICON_SIZES)
    print(f"Removed {len(removed)} file(s) from the application menu.")
    return 0


def _run_option(args: list[str]) -> int | None:
    """Handle ``--version``, ``--help`` and the launcher options; ``None`` if there is none."""
    if "--version" in args:
        print(f"{__app_name__} {__version__}")
        return 0
    if "--help" in args or "-h" in args:
        print(HELP_TEXT, end="")
        return 0
    return _run_launcher_option(args)


def report_startup_error(exc: BaseException, qt_app: object | None) -> None:
    """Make a startup failure visible: log, stderr, and a dialog when Qt is already running."""
    get_logger(__name__).error("Mathix failed to start: %s", exc, exc_info=exc)
    print(f"Mathix failed to start: {exc}", file=sys.stderr)
    if qt_app is None:
        return
    try:
        from PySide6.QtWidgets import QMessageBox  # noqa: PLC0415

        QMessageBox.critical(
            None, tr("app.startup_failed_title"), tr("app.startup_failed_text", error=exc)
        )
    except Exception:  # the dialog is a courtesy; the error is already logged and printed
        get_logger(__name__).exception("Could not show the startup error dialog")


def _show_window(window: Any, args: list[str]) -> None:
    """Show the main window, ask the first-run questions (once) and open a note if given."""
    window.show()
    window.run_onboarding_if_needed()
    note = note_argument(args)
    if note is not None:
        window.open_path(note)


def _apply_look(app: QApplication) -> ThemeManager:
    """Apply the appearance file, the font, the theme and the application identity."""
    from PySide6.QtWidgets import QApplication  # noqa: PLC0415

    from mathix.ui.resources.icons import app_icon  # noqa: PLC0415
    from mathix.ui.themes.appearance import (  # noqa: PLC0415
        apply_appearance,
        load_appearance,
    )
    from mathix.ui.themes.gruvbox import apply_app_font  # noqa: PLC0415
    from mathix.ui.themes.manager import ThemeManager  # noqa: PLC0415

    # The appearance file (colors, fonts, title sizes), then the font, then the theme the
    # user chose (dark, light or the desktop's)
    appearance = load_appearance()
    apply_appearance(appearance)
    for warning in appearance.warnings:
        get_logger(__name__).warning("appearance file: %s", warning)
    apply_app_font(app)
    theme = ThemeManager(app, load_settings().theme)
    theme.start()
    theme.watch_appearance_file()
    QApplication.setApplicationName("Mathix")
    QApplication.setDesktopFileName("mathix")  # lets the desktop match window and launcher
    QApplication.setWindowIcon(app_icon())
    return theme


def main(headless: bool = False, argv: list[str] | None = None) -> int:
    """Run the Mathix application bootstrap and return an exit code.

    Args:
        headless: If True, skip GUI creation and run in CLI/status mode.
        argv: Optional command-line arguments.

    Returns:
        ``0`` when execution completes successfully.
    """
    args = argv if argv is not None else sys.argv

    # Options that only print something and leave (no window, no Qt needed).
    handled = _run_option(args)
    if handled is not None:
        return handled

    if headless or "--headless" in args:
        print(f"{__app_name__} {__version__} (development status: {__status__})")
        print("Running in headless/CLI mode (GUI not started).")
        return 0

    app = None
    lock = InstanceLock(config_dir() / "mathix.lock")
    try:
        # Lazy imports on purpose: headless mode must work without PySide6.
        from PySide6.QtWidgets import QApplication  # noqa: PLC0415

        from mathix.ui.translations import install_qt_translations  # noqa: PLC0415
        from mathix.ui.windows import MainWindow  # noqa: PLC0415

        # The language is chosen before any window exists, so every text is built in it.
        language = set_language(resolve_language(load_settings().language))

        prefer_system_dialogs()
        existing = QApplication.instance()
        app = existing if isinstance(existing, QApplication) else QApplication(args)
        install_qt_translations(app, language)

        # One Mathix per user: two copies would overwrite each other's settings and notes.
        if not lock.acquire():
            from PySide6.QtWidgets import QMessageBox  # noqa: PLC0415

            QMessageBox.warning(
                None, tr("app.already_running_title"), tr("app.already_running_text")
            )
            return 1

        theme = _apply_look(app)

        # Create and show main window
        window = MainWindow(theme=theme)
        _show_window(window, args)

        return int(app.exec())
    except ImportError as exc:
        # Show the REAL cause: a broken import used to look like success (exit code 0).
        print(
            f"Could not import the GUI ({exc}). Install PySide6 or use --headless.", file=sys.stderr
        )
        get_logger(__name__).error("GUI import failed: %s", exc, exc_info=exc)
        return 1
    except Exception as exc:
        report_startup_error(exc, app)
        return 1
    finally:
        lock.release()
