# SPDX-License-Identifier: GPL-3.0-only
"""File operations on a library, done directly on the disk.

The disk is the source of truth (docs/decisions/0001): creating, renaming and
deleting notes or folders here means doing it on the real files, so the user
can always see the same thing in any file manager. This module has no Qt code,
so it can be tested without opening any window.

Safety rules applied to every function:
* Every path must be INSIDE the library root (so a bug can never touch files
  elsewhere on the computer) and the root itself can never be renamed/deleted.
* Names are validated (no slashes, no hidden names, not empty).
* Renaming never overwrites an existing file; deleting only moves to the trash.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from pathlib import Path

from mathix.core.errors import NoteError
from mathix.i18n import tr
from mathix.platform.atomic_write import atomic_write_text

NOTE_SUFFIX = ".md"
# Most filesystems allow 255 bytes per name; keep room for " 99" and ".md".
_MAX_NAME_BYTES = 200


# Names Windows reserves for devices ("CON", "COM1", ...), with or without an extension.
_WINDOWS_RESERVED = re.compile(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?$", re.IGNORECASE)
_WINDOWS_FORBIDDEN = set('<>:"|?*')


def _has_unsafe_character(name: str) -> bool:
    """Control, format (zero-width, bidi override...) or line-separator characters."""
    return any(unicodedata.category(char) in {"Cc", "Cf", "Zl", "Zp"} for char in name)


def sanitize_name(raw: str) -> str:
    """Validate a user-typed name and return it cleaned (trimmed).

    Raises:
        NoteError: if the name is empty, hidden (starts with a dot), contains
            a path separator, a control or invisible character, one of
            ``< > : " | ? *``, is a Windows device name (``CON``, ``NUL``...), ends
            with a dot, or is too long.
    """
    name = raw.strip()
    if not name:
        raise NoteError(tr("error.name_empty"))
    if "/" in name or "\\" in name or "\0" in name:
        raise NoteError(tr("error.name_slash"))
    if name.startswith("."):
        raise NoteError(tr("error.name_dot"))
    if len(name.encode("utf-8")) > _MAX_NAME_BYTES:
        raise NoteError(tr("error.name_long"))
    # Notes are often synced to other systems: reject what would break there, or what
    # could make a name look different from what it is.
    if (
        _has_unsafe_character(name)
        or any(char in _WINDOWS_FORBIDDEN for char in name)
        or name.endswith(".")
        or _WINDOWS_RESERVED.match(name.rstrip(" ."))
    ):
        raise NoteError(tr("error.name_chars"))
    return name


def unique_path(parent: Path, stem: str, suffix: str = "") -> Path:
    """Return a path in ``parent`` that does not exist yet.

    "Limits" -> "Limits.md"; if it exists, "Limits 2.md", "Limits 3.md", ...
    """
    candidate = parent / f"{stem}{suffix}"
    counter = 2
    while candidate.exists():
        candidate = parent / f"{stem} {counter}{suffix}"
        counter += 1
    return candidate


def save_conflict_copy(path: Path, content: str, *, stamp: str) -> Path:
    """Write ``content`` next to ``path`` as "<name> (conflict <stamp>).md" and return it.

    The word "conflict" is in the user's language.

    Used when a note changed on disk while the user had unsaved edits: their
    text is kept in a sibling file instead of being lost or overwriting the disk.
    """
    word = tr("main.conflict_word")
    copy = unique_path(path.parent, f"{path.stem} ({word} {stamp})", path.suffix)
    atomic_write_text(copy, content)
    return copy


def _is_inside(root: Path, path: Path, *, allow_root: bool) -> bool:
    """True if ``path`` is inside ``root`` (symlinks and ``..`` resolved)."""
    root_resolved = root.resolve()
    path_resolved = path.resolve()
    if path_resolved == root_resolved:
        return allow_root
    return root_resolved in path_resolved.parents


def _require_inside(root: Path, path: Path, *, allow_root: bool) -> None:
    if not _is_inside(root, path, allow_root=allow_root):
        raise NoteError(tr("error.outside_library"))


def create_note(parent: Path, title: str, *, library_root: Path) -> Path:
    """Create a new note ``<title>.md`` inside ``parent`` and return its path.

    A name that already exists gets a number ("Title 2.md"). The new file starts
    with the title as a Markdown heading.
    """
    _require_inside(library_root, parent, allow_root=True)
    if not parent.is_dir():
        raise NoteError(tr("error.destination_missing"))
    name = sanitize_name(title)
    if name.lower().endswith(NOTE_SUFFIX):  # avoid "Title.md.md"
        name = sanitize_name(name[: -len(NOTE_SUFFIX)])
    target = unique_path(parent, name, NOTE_SUFFIX)
    atomic_write_text(target, f"# {name}\n\n")
    return target


def create_folder(parent: Path, name: str, *, library_root: Path) -> Path:
    """Create a new sub-folder inside ``parent`` and return its path."""
    _require_inside(library_root, parent, allow_root=True)
    if not parent.is_dir():
        raise NoteError(tr("error.destination_missing"))
    target = unique_path(parent, sanitize_name(name))
    target.mkdir()
    return target


def rename_entry(path: Path, new_name: str, *, library_root: Path) -> Path:
    """Rename a note or folder and return the new path.

    Notes keep their ``.md`` extension. Never overwrites: if the new name is
    taken, a ``NoteError`` is raised and nothing changes.
    """
    _require_inside(library_root, path, allow_root=False)
    if not path.exists():
        raise NoteError(tr("error.item_missing"))
    name = sanitize_name(new_name)
    if path.is_file():
        if name.lower().endswith(path.suffix.lower()) and path.suffix:
            name = sanitize_name(name[: -len(path.suffix)])
        name = f"{name}{path.suffix}"
    target = path.with_name(name)
    if target == path:
        return path
    # Path.rename silently replaces an existing file on Linux, so check first.
    if target.exists():
        raise NoteError(tr("error.already_exists", name=name))
    path.rename(target)
    return target


def move_entry(path: Path, destination: Path, *, library_root: Path) -> Path:
    """Move a note, image or folder into the folder ``destination`` and return the new path.

    Used by drag and drop in the sidebar. Never overwrites: if the destination already holds
    an item with the same name, a ``NoteError`` is raised and nothing changes. A folder can
    not be moved into itself or into one of its own sub-folders. Dropping an item on the
    folder it already lives in changes nothing and returns the same path.
    """
    # Both ends must be inside the library, and the library root itself never moves.
    _require_inside(library_root, path, allow_root=False)
    _require_inside(library_root, destination, allow_root=True)
    if not path.exists():
        raise NoteError(tr("error.item_missing"))
    if not destination.is_dir():
        raise NoteError(tr("error.destination_missing"))
    # Dropping on its own folder is a no-op, not an error: the user just let go too early.
    if path.parent.resolve() == destination.resolve():
        return path
    # A folder inside itself would vanish from the tree (and the disk call would fail).
    if path.is_dir() and _is_inside(path, destination, allow_root=True):
        raise NoteError(tr("error.move_into_itself"))
    target = destination / path.name
    # Path.rename silently replaces an existing file on Linux, so check first.
    if target.exists():
        raise NoteError(tr("error.already_exists", name=path.name))
    path.rename(target)
    return target


def trash_entry(path: Path, trasher: Callable[[str], bool], *, library_root: Path) -> None:
    """Move a note or folder to the system trash (never a permanent delete).

    ``trasher`` does the real move and returns True on success. It is passed in
    so this module stays free of Qt; the app passes ``QFile.moveToTrash``.
    """
    _require_inside(library_root, path, allow_root=False)
    if not path.exists():
        raise NoteError(tr("error.item_missing"))
    if not trasher(str(path)):
        raise NoteError(tr("error.trash_failed"))
