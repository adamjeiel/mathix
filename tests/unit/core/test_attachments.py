# SPDX-License-Identifier: GPL-3.0-only
"""Saving pasted images into the library and resolving image links safely (no Qt)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from mathix.core.attachments import (
    ATTACHMENT_FOLDER,
    MAX_ATTACHMENT_BYTES,
    copy_image_file,
    image_link,
    is_image_name,
    markdown_image,
    new_image_name,
    resolve_image_target,
    save_image_bytes,
)
from mathix.core.errors import NoteError

NOW = datetime(2026, 12, 10, 4, 21, 0)
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


def test_names_follow_the_time() -> None:
    assert new_image_name(NOW) == "img-20261210-042100.png"
    assert new_image_name(NOW, ".JPG") == "img-20261210-042100.jpg"


@pytest.mark.parametrize(
    ("name", "expected"),
    [("a.png", True), ("A.JPEG", True), ("a.svg", True), ("a.md", False), ("png", False)],
)
def test_image_names(name: str, expected: bool) -> None:
    assert is_image_name(name) is expected


def test_pasted_data_goes_to_the_attachment_folder(tmp_path: Path) -> None:
    path = save_image_bytes(tmp_path, PNG, ".png", NOW)
    assert path == tmp_path / ATTACHMENT_FOLDER / "img-20261210-042100.png"
    assert path.read_bytes() == PNG


def test_two_pastes_in_the_same_second_do_not_overwrite(tmp_path: Path) -> None:
    first = save_image_bytes(tmp_path, PNG, ".png", NOW)
    second = save_image_bytes(tmp_path, PNG + b"1", ".png", NOW)
    assert first != second
    assert second.name == "img-20261210-042100-2.png"
    assert first.read_bytes() == PNG


def test_only_images_can_be_saved_and_not_too_big(tmp_path: Path) -> None:
    with pytest.raises(NoteError):
        save_image_bytes(tmp_path, b"x", ".exe", NOW)
    with pytest.raises(NoteError):
        save_image_bytes(tmp_path, b"x" * (MAX_ATTACHMENT_BYTES + 1), ".png", NOW)
    assert not (tmp_path / ATTACHMENT_FOLDER).exists() or not list(
        (tmp_path / ATTACHMENT_FOLDER).iterdir()
    )


def test_a_dropped_file_is_copied_and_the_original_stays(tmp_path: Path) -> None:
    library = tmp_path / "lib"
    library.mkdir()
    source = tmp_path / "foto.png"
    source.write_bytes(PNG)
    copied = copy_image_file(library, source)
    assert copied == library / ATTACHMENT_FOLDER / "foto.png"
    assert copied.read_bytes() == PNG
    assert source.exists()
    assert copy_image_file(library, source).name == "foto-2.png"  # same name again


def test_a_file_already_in_the_folder_is_used_as_it_is(tmp_path: Path) -> None:
    folder = tmp_path / ATTACHMENT_FOLDER
    folder.mkdir()
    existing = folder / "a.png"
    existing.write_bytes(PNG)
    assert copy_image_file(tmp_path, existing) == existing


def test_copy_refuses_other_files_and_missing_ones(tmp_path: Path) -> None:
    text = tmp_path / "nota.md"
    text.write_text("x", encoding="utf-8")
    with pytest.raises(NoteError):
        copy_image_file(tmp_path, text)
    with pytest.raises(NoteError):
        copy_image_file(tmp_path, tmp_path / "falta.png")


def test_link_is_relative_to_the_note(tmp_path: Path) -> None:
    image = tmp_path / ATTACHMENT_FOLDER / "a b.png"
    assert image_link(tmp_path / "n.md", image) == "Anexos/a%20b.png"
    deep = tmp_path / "Estudos" / "Calculo" / "n.md"
    assert image_link(deep, image) == "../../Anexos/a%20b.png"


def test_markdown_image() -> None:
    assert markdown_image("Anexos/a.png") == "![](Anexos/a.png)"
    assert markdown_image("a.png", "foto") == "![foto](a.png)"


@pytest.fixture
def library(tmp_path: Path) -> Path:
    (tmp_path / ATTACHMENT_FOLDER).mkdir()
    (tmp_path / ATTACHMENT_FOLDER / "a b.png").write_bytes(PNG)
    (tmp_path / "Estudos").mkdir()
    (tmp_path / "Estudos" / "n.md").write_text("x", encoding="utf-8")
    (tmp_path / "segredo.txt").write_text("x", encoding="utf-8")
    return tmp_path


def test_resolving_a_link_made_by_image_link_gives_the_file(library: Path) -> None:
    note = library / "Estudos" / "n.md"
    link = image_link(note, library / ATTACHMENT_FOLDER / "a b.png")
    assert (
        resolve_image_target(link, note, library)
        == (library / ATTACHMENT_FOLDER / "a b.png").resolve()
    )


@pytest.mark.parametrize(
    "target",
    [
        "https://exemplo.com/a.png",
        "file:///etc/passwd.png",
        "C:/Users/x/a.png",
        "/etc/passwd.png",
        "../../fora.png",
        "../segredo.txt",
        "../Anexos/falta.png",
        "",
    ],
)
def test_unsafe_or_missing_targets_are_refused(library: Path, target: str) -> None:
    assert resolve_image_target(target, library / "Estudos" / "n.md", library) is None


def test_a_link_cannot_climb_out_of_the_library(library: Path, tmp_path_factory) -> None:
    outside = tmp_path_factory.mktemp("fora") / "x.png"
    outside.write_bytes(PNG)
    note = library / "Estudos" / "n.md"
    assert resolve_image_target(str(outside), note, library) is None
    nested = library / "Estudos" / "n.md"
    assert resolve_image_target("../../" + outside.parent.name + "/x.png", nested, library) is None


def test_without_a_library_only_the_note_folder_is_allowed(tmp_path: Path) -> None:
    note = tmp_path / "n.md"
    note.write_text("x", encoding="utf-8")
    (tmp_path / "a.png").write_bytes(PNG)
    assert resolve_image_target("a.png", note, None) == (tmp_path / "a.png").resolve()
    assert resolve_image_target("../a.png", note, None) is None
    assert resolve_image_target("a.png", None, None) is None


def test_a_symlink_that_leaves_the_library_is_refused(library: Path, tmp_path_factory) -> None:
    outside = tmp_path_factory.mktemp("alvo") / "x.png"
    outside.write_bytes(PNG)
    link = library / ATTACHMENT_FOLDER / "atalho.png"
    link.symlink_to(outside)
    assert (
        resolve_image_target("../Anexos/atalho.png", library / "Estudos" / "n.md", library) is None
    )


def test_images_can_go_to_another_folder(tmp_path: Path) -> None:
    path = save_image_bytes(tmp_path, PNG, now=NOW, folder_name="midia/imagens")
    assert path.parent == tmp_path / "midia" / "imagens"
    assert path.read_bytes() == PNG


def test_an_unsafe_folder_name_falls_back_to_the_default(tmp_path: Path) -> None:
    path = save_image_bytes(tmp_path, PNG, now=NOW, folder_name="../fora")
    assert path.parent == tmp_path / ATTACHMENT_FOLDER
