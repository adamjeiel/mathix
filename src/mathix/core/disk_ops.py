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

from collections.abc import Callable
from pathlib import Path

from mathix.core.errors import NoteError
from mathix.platform.atomic_write import atomic_write_text

NOTE_SUFFIX = ".md"
# Most filesystems allow 255 bytes per name; keep room for " 99" and ".md".
_MAX_NAME_BYTES = 200


def sanitize_name(raw: str) -> str:
    """Validate a user-typed name and return it cleaned (trimmed).

    Raises:
        NoteError: if the name is empty, hidden (starts with a dot), contains
            a path separator or a NUL character, or is too long.
    """
    name = raw.strip()
    if not name:
        raise NoteError("The name cannot be empty.")
    if "/" in name or "\\" in name or "\0" in name:
        raise NoteError('The name cannot contain "/" or "\\".')
    if name.startswith("."):
        raise NoteError("The name cannot start with a dot (it would be hidden).")
    if len(name.encode("utf-8")) > _MAX_NAME_BYTES:
        raise NoteError("The name is too long.")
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
    """Write ``content`` next to ``path`` as "<name> (conflito <stamp>).md" and return it.

    Used when a note changed on disk while the user had unsaved edits: their
    text is kept in a sibling file instead of being lost or overwriting the disk.
    """
    copy = unique_path(path.parent, f"{path.stem} (conflito {stamp})", path.suffix)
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
        raise NoteError("That location is outside the current library.")


def create_note(parent: Path, title: str, *, library_root: Path) -> Path:
    """Create a new note ``<title>.md`` inside ``parent`` and return its path.

    A name that already exists gets a number ("Title 2.md"). The new file starts
    with the title as a Markdown heading.
    """
    _require_inside(library_root, parent, allow_root=True)
    if not parent.is_dir():
        raise NoteError("The destination folder does not exist.")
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
        raise NoteError("The destination folder does not exist.")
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
        raise NoteError("The item no longer exists.")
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
        raise NoteError(f'"{name}" already exists in this folder.')
    path.rename(target)
    return target


def trash_entry(path: Path, trasher: Callable[[str], bool], *, library_root: Path) -> None:
    """Move a note or folder to the system trash (never a permanent delete).

    ``trasher`` does the real move and returns True on success. It is passed in
    so this module stays free of Qt; the app passes ``QFile.moveToTrash``.
    """
    _require_inside(library_root, path, allow_root=False)
    if not path.exists():
        raise NoteError("The item no longer exists.")
    if not trasher(str(path)):
        raise NoteError("Could not move the item to the trash.")
