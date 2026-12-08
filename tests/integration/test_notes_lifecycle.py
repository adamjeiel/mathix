# SPDX-License-Identifier: GPL-3.0-only
"""Several parts working together on real files (no Qt): a note's whole life on disk."""

from __future__ import annotations

import zipfile
from pathlib import Path

from mathix.core.disk_ops import create_note, rename_entry
from mathix.platform.backup import (
    backup_dir_for,
    list_backups,
    needs_backup,
    restore_backup,
    run_backup,
)
from mathix.platform.file_stamp import changed_since, take_stamp
from mathix.platform.text_file import read_text_file, write_text_file


def test_create_edit_back_up_rename_and_restore(tmp_path: Path) -> None:
    library = tmp_path / "Library"
    library.mkdir()
    backups = tmp_path / "backups"

    note = create_note(library, "Limits", library_root=library)
    text, fmt = read_text_file(note)
    assert text == "# Limits\n\n"

    write_text_file(note, text + "$x^2$\n", fmt)
    assert run_backup(library, backups, keep=3) is not None
    assert needs_backup(library, backup_dir_for(backups, library)) is False

    renamed = rename_entry(note, "Limits and continuity", library_root=library)
    assert needs_backup(library, backup_dir_for(backups, library)) is True  # the name changed

    archive = list_backups(backup_dir_for(backups, library))[0]
    with zipfile.ZipFile(archive) as zf:
        assert zf.namelist() == ["Limits.md"]
    restored = restore_backup(archive, tmp_path / "restored")
    assert restored[0].read_text(encoding="utf-8") == "# Limits\n\n$x^2$\n"
    assert renamed.exists()


def test_windows_note_survives_an_edit_with_its_line_endings(tmp_path: Path) -> None:
    note = tmp_path / "windows.md"
    note.write_bytes(b"\xef\xbb\xbf# Title\r\n\r\nline\r\n")
    text, fmt = read_text_file(note)
    write_text_file(note, text.replace("line", "edited line"), fmt)
    assert note.read_bytes() == b"\xef\xbb\xbf# Title\r\n\r\nedited line\r\n"


def test_a_change_made_by_another_program_is_noticed(tmp_path: Path) -> None:
    note = tmp_path / "shared.md"
    note.write_text("one\n", encoding="utf-8")
    stamp = take_stamp(note)
    assert changed_since(note, stamp) is False
    note.write_text("changed elsewhere, and longer\n", encoding="utf-8")
    assert changed_since(note, stamp) is True
