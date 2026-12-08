# SPDX-License-Identifier: GPL-3.0-only
"""Reading and writing notes without changing their line endings or BOM."""

from __future__ import annotations

from pathlib import Path

import pytest

from mathix.platform.text_file import TextFormat, read_text_file, write_text_file

BOM = b"\xef\xbb\xbf"


@pytest.mark.parametrize(
    "original",
    [
        b"# Title\n\nbody\n",
        b"# Title\r\n\r\nbody\r\n",
        BOM + b"# Title\n\nbody\n",
        BOM + b"# Title\r\n\r\nbody\r\n",
        b"no newline at the end",
        b"",
    ],
)
def test_open_and_save_without_edits_gives_the_same_bytes(tmp_path: Path, original: bytes) -> None:
    path = tmp_path / "note.md"
    path.write_bytes(original)
    text, fmt = read_text_file(path)
    write_text_file(path, text, fmt)
    assert path.read_bytes() == original


def test_crlf_note_only_changes_the_edited_part(tmp_path: Path) -> None:
    path = tmp_path / "note.md"
    path.write_bytes(b"# Title\r\n\r\nline one\r\nline two\r\n")
    text, fmt = read_text_file(path)
    assert text == "# Title\n\nline one\nline two\n"  # the editor only ever sees "\n"
    assert fmt == TextFormat(newline="\r\n", bom=False)
    write_text_file(path, text.replace("one", "1"), fmt)
    assert path.read_bytes() == b"# Title\r\n\r\nline 1\r\nline two\r\n"


def test_bom_is_kept_in_the_file_but_hidden_from_the_text(tmp_path: Path) -> None:
    path = tmp_path / "note.md"
    path.write_bytes(BOM + "# Título\n".encode())
    text, fmt = read_text_file(path)
    assert text == "# Título\n"
    assert fmt.bom is True
    write_text_file(path, text + "more\n", fmt)
    assert path.read_bytes() == BOM + "# Título\nmore\n".encode()


def test_a_file_without_bom_does_not_get_one(tmp_path: Path) -> None:
    path = tmp_path / "note.md"
    path.write_bytes(b"plain\n")
    text, fmt = read_text_file(path)
    write_text_file(path, text + "x\n", fmt)
    assert not path.read_bytes().startswith(BOM)


def test_mixed_endings_use_the_most_common_style(tmp_path: Path) -> None:
    path = tmp_path / "note.md"
    path.write_bytes(b"a\r\nb\r\nc\n")
    text, fmt = read_text_file(path)
    assert text == "a\nb\nc\n"
    assert fmt.newline == "\r\n"


def test_a_tie_or_no_newline_means_lf(tmp_path: Path) -> None:
    path = tmp_path / "note.md"
    path.write_bytes(b"a\r\nb\n")
    assert read_text_file(path)[1].newline == "\n"
    path.write_bytes(b"single line")
    assert read_text_file(path)[1].newline == "\n"


def test_text_that_is_not_utf8_raises(tmp_path: Path) -> None:
    path = tmp_path / "note.md"
    path.write_bytes(b"\xff\xfe\x00bad")
    with pytest.raises(UnicodeDecodeError):
        read_text_file(path)


def test_the_default_format_is_lf_without_bom() -> None:
    assert TextFormat() == TextFormat(newline="\n", bom=False)
