# SPDX-License-Identifier: GPL-3.0-only
"""Images that belong to a note: saving them next to the library and finding them again.

A pasted image becomes a file in the library's ``Anexos`` folder and the note gets a normal
Markdown link to it, so the note stays plain text and works in any other Markdown reader.
Nothing here uses Qt.
"""

from __future__ import annotations

import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, unquote

from mathix.core.disk_ops import sanitize_name
from mathix.core.errors import NoteError
from mathix.i18n import tr
from mathix.platform.atomic_write import atomic_write_bytes
from mathix.platform.settings import DEFAULT_ATTACHMENT_FOLDER, clean_attachment_folder
from mathix.platform.text_file import read_text_file, write_text_file

ATTACHMENT_FOLDER = DEFAULT_ATTACHMENT_FOLDER  # the folder name when Settings does not change it
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg")
MAX_ATTACHMENT_BYTES = 50 * 1024 * 1024  # largest image that is saved
MAX_PREVIEW_BYTES = 30 * 1024 * 1024  # largest image the popup opens

_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")  # http:, file:, C: ...
_IMAGE_LINK = re.compile(r"(!\[[^\]\n]*\]\()([^)\n]+)(\))")  # ![alt](target)
_FENCES = ("```", "'''")  # lines between two of these are code: links there are left alone


def is_image_name(name: str) -> bool:
    """True when the file name ends in a suffix Mathix treats as an image."""
    return Path(name).suffix.lower() in IMAGE_SUFFIXES


def new_image_name(now: datetime, suffix: str = ".png") -> str:
    """``img-20261210-042100.png``: sorts by time and is the same on every system."""
    return f"img-{now:%Y%m%d-%H%M%S}{suffix.lower()}"


def _free_path(folder: Path, stem: str, suffix: str) -> Path:
    candidate = folder / f"{stem}{suffix}"
    counter = 2
    while candidate.exists():
        candidate = folder / f"{stem}-{counter}{suffix}"
        counter += 1
    return candidate


def _check_suffix(suffix: str) -> str:
    suffix = suffix.lower()
    if suffix not in IMAGE_SUFFIXES:
        raise NoteError(tr("error.attach_type"))
    return suffix


def save_image_bytes(
    root: Path,
    data: bytes,
    suffix: str = ".png",
    now: datetime | None = None,
    folder_name: str = ATTACHMENT_FOLDER,
) -> Path:
    """Write pasted image data to ``root/<folder_name>`` under a new name; return its path."""
    suffix = _check_suffix(suffix)
    if len(data) > MAX_ATTACHMENT_BYTES:
        raise NoteError(tr("error.attach_big"))
    folder = root / clean_attachment_folder(folder_name)
    folder.mkdir(parents=True, exist_ok=True)
    stem = Path(new_image_name(now or datetime.now(), suffix)).stem
    path = _free_path(folder, stem, suffix)
    atomic_write_bytes(path, data)
    return path


def copy_image_file(root: Path, source: Path, folder_name: str = ATTACHMENT_FOLDER) -> Path:
    """Copy an image file (dropped or pasted as a file) into ``root/<folder_name>``.

    A file that is already in the folder is used as it is.
    """
    suffix = _check_suffix(source.suffix)
    folder = root / clean_attachment_folder(folder_name)
    if source.parent.resolve() == folder.resolve() and source.is_file():
        return source
    if not source.is_file():
        raise NoteError(tr("error.attach_missing"))
    if source.stat().st_size > MAX_ATTACHMENT_BYTES:
        raise NoteError(tr("error.attach_big"))
    stem = sanitize_name(source.stem)
    folder.mkdir(parents=True, exist_ok=True)
    path = _free_path(folder, stem, suffix)
    shutil.copyfile(source, path)
    return path


def image_link(note: Path, image: Path) -> str:
    """The path to write in the note: relative to the note's folder, with ``/`` and ``%20``."""
    relative = os.path.relpath(image, note.parent)
    return quote(Path(relative).as_posix())


def resolve_image_target(target: str, note: Path | None, root: Path | None) -> Path | None:
    """The image file a link points to, or ``None`` when it must not be shown.

    Only files inside the library (or, with no library, next to the note) are shown: web
    addresses, other drives and links that climb out of the library with ``..`` are refused,
    so a note you open cannot make Mathix read arbitrary files. The file must have an image
    suffix and be no bigger than ``MAX_PREVIEW_BYTES``.
    """
    decoded = unquote(target.strip())
    if not decoded or _SCHEME.match(decoded) or decoded.startswith(("/", "\\")):
        return None
    base = note.parent if note is not None else root
    limit = root if root is not None else base
    if base is None or limit is None:
        return None
    try:
        path = (base / decoded).resolve()
        inside = path.is_relative_to(limit.resolve())
        ok = inside and is_image_name(path.name) and path.is_file()
        return path if ok and path.stat().st_size <= MAX_PREVIEW_BYTES else None
    except (OSError, ValueError):
        return None


def _relink_text(text: str, old_note: Path, new_note: Path, root: Path) -> str:
    """``text`` with every image link rewritten so it still reaches its file from ``new_note``."""
    new_base = new_note.parent.resolve()
    in_code = False
    lines = []
    for line in text.split("\n"):
        stripped = line.strip()
        # A one-line ```code``` is not a fence: it neither opens nor closes a block.
        one_line = len(stripped) > 6 and any(
            stripped.startswith(f) and stripped.endswith(f) for f in _FENCES
        )
        if stripped.startswith(_FENCES) and not one_line:
            in_code = not in_code  # a fence line opens or closes a code block
            lines.append(line)
        elif in_code:
            lines.append(line)  # links inside code are examples, not images
        else:
            lines.append(
                _IMAGE_LINK.sub(lambda match: _relinked(match, old_note, new_base, root), line)
            )
    return "\n".join(lines)


def _relinked(match: re.Match[str], old_note: Path, new_base: Path, root: Path) -> str:
    """One ``![alt](target)`` rewritten for the note's new folder (unchanged if not an image
    of the library, if it has a title, or if it already works from the new place)."""
    target = match.group(2)
    # Only plain links are touched: web addresses and links with a "title" stay as written.
    image = None if " " in target.strip() else resolve_image_target(target, old_note, root)
    if image is None:
        return match.group(0)
    link = quote(Path(os.path.relpath(image, new_base)).as_posix())
    return f"{match.group(1)}{link}{match.group(3)}"


def relink_images_after_move(
    old_path: Path, new_path: Path, root: Path, *, dry_run: bool = False
) -> int:
    """Keep image links working after a note (or a folder of notes) was moved.

    Image links are written relative to the note's folder, so moving a note to a folder at
    another depth would break them. For every moved ``.md`` file, each plain image link that
    pointed to an existing image of the library is rewritten to reach the same image from the
    new place, and the file is saved atomically. Nothing else in the note changes. Returns how
    many notes were changed. ``old_path`` no longer needs to exist. With ``dry_run`` nothing
    is written: the result is how many notes *would* change (used to tell the user that links
    were left alone).
    """
    if new_path.is_dir():
        pairs = [
            (old_path / note.relative_to(new_path), note) for note in sorted(new_path.rglob("*.md"))
        ]
    elif new_path.suffix.lower() == ".md":
        pairs = [(old_path, new_path)]
    else:
        return 0
    changed = 0
    for old_note, new_note in pairs:
        try:
            text, text_format = read_text_file(new_note)
        except (OSError, UnicodeDecodeError):
            continue  # an unreadable note is left exactly as it is
        updated = _relink_text(text, old_note, new_note, root)
        if updated != text:
            if not dry_run:
                write_text_file(new_note, updated, text_format)
            changed += 1
    return changed
