# SPDX-License-Identifier: GPL-3.0-only
"""Read and write notes without changing their line endings or BOM.

The editor always works with ``"\\n"``. A note written on Windows may use ``"\\r\\n"`` and
may start with a UTF-8 BOM. We remember that format when the note is opened and apply it
again when saving, so opening and saving a note changes only what the user edited.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from mathix.platform.atomic_write import atomic_write_text

_BOM = b"\xef\xbb\xbf"


@dataclass(frozen=True, slots=True)
class TextFormat:
    """How a note is stored on disk: its line ending and whether it starts with a BOM."""

    newline: str = "\n"
    bom: bool = False


def read_text_file(path: Path) -> tuple[str, TextFormat]:
    """Return the text (with ``"\\n"`` endings, no BOM) and the format found on disk.

    Raises ``UnicodeDecodeError`` if the file is not UTF-8 and ``OSError`` if unreadable.
    """
    raw = path.read_bytes()
    bom = raw.startswith(_BOM)
    if bom:
        raw = raw[len(_BOM) :]
    text = raw.decode("utf-8")
    crlf = text.count("\r\n")
    lone_lf = text.count("\n") - crlf
    newline = "\r\n" if crlf > lone_lf else "\n"
    if crlf:
        text = text.replace("\r\n", "\n")
    return text, TextFormat(newline=newline, bom=bom)


def write_text_file(path: Path, text: str, text_format: TextFormat) -> None:
    """Atomically write ``text`` (with ``"\\n"`` endings) using ``text_format``."""
    content = ("\ufeff" if text_format.bom else "") + text
    atomic_write_text(path, content, newline=text_format.newline)
