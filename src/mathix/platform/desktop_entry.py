# SPDX-License-Identifier: GPL-3.0-only
"""Put Mathix in the desktop's application menu (a ``.desktop`` launcher, no Qt).

The Linux desktop lists programs from ``.desktop`` files. This module writes one into the
user's own folder (``~/.local/share/applications``) together with the icon, so nothing
needs administrator rights and nothing outside the home folder is touched. It is reached
with ``mathix --install-desktop`` and undone with ``mathix --uninstall-desktop``.

The ``Exec`` line points at the Python that ran the command, so a launcher installed from
a virtual environment keeps using that environment.
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path

from mathix.platform.atomic_write import atomic_write_text
from mathix.platform.paths import data_dir

APP_ID = "mathix"  # file name of the launcher and name of the icon
ICON_SIZES = (32, 64, 128, 256, 512)  # the PNG sizes shipped in ui/resources/icons
DESKTOP_FILE_NAME = f"{APP_ID}.desktop"

_ENTRY = """\
[Desktop Entry]
Type=Application
Version=1.5
Name=Mathix
GenericName=Math notebook
GenericName[pt_BR]=Caderno de matemática
GenericName[es]=Cuaderno de matemáticas
GenericName[de]=Mathe-Notizbuch
Comment=Offline Markdown notebook for studying math and engineering
Comment[pt_BR]=Caderno Markdown offline para estudar matemática e engenharia
Comment[es]=Cuaderno Markdown sin conexión para estudiar matemáticas e ingeniería
Comment[de]=Offline-Markdown-Notizbuch zum Lernen von Mathematik und Technik
Exec={exec_line} %f
Icon={icon}
Terminal=false
MimeType=text/markdown;text/x-markdown;
Categories=Education;Science;Math;TextEditor;
Keywords=math;notes;markdown;latex;study;
StartupNotify=true
StartupWMClass=Mathix
"""

# Characters that make an ``Exec`` argument need quotes (Desktop Entry specification).
_NEEDS_QUOTES = set(" \t\n\"'\\><~|&;$*?#()`")


def quote_exec_argument(argument: str) -> str:
    """One word of the ``Exec`` line, quoted the way the specification asks."""
    escaped = argument.replace("%", "%%")  # a lone % means a field code
    if not any(char in _NEEDS_QUOTES for char in escaped):
        return escaped
    for char in ("\\", '"', "`", "$"):
        escaped = escaped.replace(char, "\\" + char)
    return f'"{escaped}"'


def render_desktop_entry(exec_command: Sequence[str], icon: str = APP_ID) -> str:
    """The text of the ``.desktop`` file that starts ``exec_command``."""
    exec_line = " ".join(quote_exec_argument(part) for part in exec_command)
    return _ENTRY.format(exec_line=exec_line, icon=icon)


def data_home() -> Path:
    """``~/.local/share`` (or ``$XDG_DATA_HOME``): where the desktop looks for launchers."""
    return data_dir().parent


def launcher_path(home: Path | None = None) -> Path:
    return (home or data_home()) / "applications" / DESKTOP_FILE_NAME


def icon_path(size: int, home: Path | None = None) -> Path:
    return (home or data_home()) / "icons" / "hicolor" / f"{size}x{size}" / "apps" / f"{APP_ID}.png"


def install_launcher(
    exec_command: Sequence[str],
    icon_files: Mapping[int, Path],
    home: Path | None = None,
    *,
    refresh: bool = True,
) -> list[Path]:
    """Write the launcher and copy the icons. Returns every file written.

    Args:
        exec_command: the command that starts Mathix, for example ``[python, "-m", "mathix"]``.
        icon_files: icon image by pixel size (a square PNG each).
        home: the data folder to write into (tests pass a temporary one).
        refresh: ask the desktop to re-read its menu and icon caches afterwards.
    """
    written: list[Path] = []
    entry = launcher_path(home)
    entry.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(entry, render_desktop_entry(exec_command))
    written.append(entry)
    for size, source in sorted(icon_files.items()):
        target = icon_path(size, home)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        written.append(target)
    if refresh:
        _refresh_desktop_caches(entry.parent, (home or data_home()) / "icons" / "hicolor")
    return written


def uninstall_launcher(
    icon_sizes: Sequence[int], home: Path | None = None, *, refresh: bool = True
) -> list[Path]:
    """Remove what :func:`install_launcher` wrote. Returns the files that were removed."""
    removed: list[Path] = []
    candidates = [launcher_path(home), *(icon_path(size, home) for size in icon_sizes)]
    for path in candidates:
        if path.is_file():
            path.unlink()
            removed.append(path)
    if refresh and removed:
        _refresh_desktop_caches(
            launcher_path(home).parent, (home or data_home()) / "icons" / "hicolor"
        )
    return removed


def _refresh_desktop_caches(applications: Path, icon_theme: Path) -> None:
    """Best effort: the menu usually notices by itself, these just make it quicker."""
    commands = (
        ["update-desktop-database", str(applications)],
        ["gtk-update-icon-cache", "-f", "-t", str(icon_theme)],
    )
    for command in commands:
        if shutil.which(command[0]) is None:
            continue
        try:
            subprocess.run(command, check=False, capture_output=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            continue  # a failed refresh never matters: the launcher is already written
