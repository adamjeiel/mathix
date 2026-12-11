# SPDX-License-Identifier: GPL-3.0-only
"""Searching the text of a library: matching rules, ordering, limits and unreadable files."""

from __future__ import annotations

from pathlib import Path

from mathix.core.search import (
    SNIPPET_WIDTH,
    SearchHit,
    fold,
    query_terms,
    search_notes,
    search_text,
)


def make_library(tmp_path: Path) -> Path:
    (tmp_path / "Estudos").mkdir()
    (tmp_path / ".mathix").mkdir()
    (tmp_path / "Estudos" / "calculo.md").write_text(
        "# Cálculo\nA integral de Gauss\n\nlimites e derivadas\n", encoding="utf-8"
    )
    (tmp_path / "leitura.md").write_text("Integral definida\nnada aqui\n", encoding="utf-8")
    (tmp_path / ".mathix" / "oculta.md").write_text("integral secreta\n", encoding="utf-8")
    (tmp_path / "foto.png").write_bytes(b"integral")  # not a note
    return tmp_path


def lines(hits: list[SearchHit]) -> list[tuple[str, int]]:
    return [(hit.path.name, hit.line) for hit in hits]


def test_fold_ignores_case_and_accents_but_keeps_the_length() -> None:
    assert fold("Cálculo ÇÃO") == "calculo cao"
    for text in ("Straße", "İstanbul", "naïve 😀 ñ"):
        assert len(fold(text)) == len(text)


def test_short_or_empty_queries_search_nothing(tmp_path: Path) -> None:
    root = make_library(tmp_path)
    assert query_terms("  ") == [] and query_terms("a") == []
    assert list(search_notes(root, "a")) == []
    assert list(search_notes(root, "")) == []


def test_finds_lines_ignoring_case_accents_and_hidden_folders(tmp_path: Path) -> None:
    root = make_library(tmp_path)
    hits = list(search_notes(root, "INTEGRAL"))
    assert lines(hits) == [("calculo.md", 2), ("leitura.md", 1)]
    assert [hit.text for hit in hits] == ["A integral de Gauss", "Integral definida"]
    assert [hit.text[hit.start : hit.end] for hit in hits] == ["integral", "Integral"]
    assert lines(list(search_notes(root, "calculo"))) == [("calculo.md", 0), ("calculo.md", 1)]


def test_all_words_must_be_on_the_same_line(tmp_path: Path) -> None:
    root = make_library(tmp_path)
    assert lines(list(search_notes(root, "gauss integral"))) == [("calculo.md", 2)]
    assert list(search_notes(root, "gauss definida")) == []


def test_a_file_name_match_comes_first_and_has_line_zero(tmp_path: Path) -> None:
    root = make_library(tmp_path)
    hits = list(search_notes(root, "estudos"))
    assert lines(hits) == [("calculo.md", 0)]
    assert hits[0].text == "Estudos/calculo.md"


def test_the_limit_and_cancelling_stop_the_search(tmp_path: Path) -> None:
    root = make_library(tmp_path)
    assert len(list(search_notes(root, "integral", limit=1))) == 1
    assert list(search_notes(root, "integral", is_cancelled=lambda: True)) == []
    seen: list[int] = []

    def cancel_after_first() -> bool:
        seen.append(1)
        return len(seen) > 1

    assert lines(list(search_notes(root, "integral", is_cancelled=cancel_after_first))) == [
        ("calculo.md", 2)
    ]


def test_unreadable_and_huge_files_are_skipped(tmp_path: Path) -> None:
    root = make_library(tmp_path)
    (root / "binario.md").write_bytes(b"\xff\xfe integral \xff")
    (root / "grande.md").write_text("integral " * 300_000, encoding="utf-8")
    assert lines(list(search_notes(root, "integral"))) == [("calculo.md", 2), ("leitura.md", 1)]


def test_a_long_line_is_cut_around_the_match() -> None:
    line = "x" * 400 + " alvo " + "y" * 400
    (hit,) = search_text(Path("n.md"), line, ["alvo"])
    assert len(hit.text) <= SNIPPET_WIDTH + 4
    assert hit.text[hit.start : hit.end] == "alvo"
    assert hit.text.startswith("… ") and hit.text.endswith(" …")


def test_indentation_is_dropped_and_positions_follow() -> None:
    (hit,) = search_text(Path("n.md"), "      - tarefa alvo", ["alvo"])
    assert hit.text == "- tarefa alvo"
    assert hit.text[hit.start : hit.end] == "alvo"


def test_windows_line_endings_and_blank_lines_are_fine(tmp_path: Path) -> None:
    (tmp_path / "w.md").write_bytes(b"a\r\n\r\nintegral\r\n")
    assert lines(list(search_notes(tmp_path, "integral"))) == [("w.md", 3)]
