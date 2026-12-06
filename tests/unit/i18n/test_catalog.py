# SPDX-License-Identifier: GPL-3.0-only
"""The translation files: complete, consistent and actually used (no Qt)."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import pytest

from mathix.editor.markdown.cheatsheet import CHEAT_SHEET
from mathix.i18n import (
    DEFAULT_LANGUAGE,
    LANGUAGE_NAMES,
    LANGUAGES,
    current_language,
    detect_system_language,
    resolve_language,
    set_language,
    tr,
    tr_plural,
    tr_symbol,
)
from mathix.i18n.catalog import load_catalog
from mathix.math.symbols import SymbolCatalog

SOURCE = Path(__file__).resolve().parents[3] / "src" / "mathix"
FIELD = re.compile(r"\{(\w+)\}")
DYNAMIC_PREFIXES = ("cheat.", "symbol.")  # keys built at run time, checked separately


@pytest.fixture(autouse=True)
def _english_after_each_test() -> Iterator[None]:
    yield
    set_language(DEFAULT_LANGUAGE)


def _source_text() -> str:
    return "\n".join(path.read_text(encoding="utf-8") for path in SOURCE.rglob("*.py"))


# -- the files themselves -------------------------------------------------------------


@pytest.mark.parametrize("code", LANGUAGES)
def test_every_language_has_exactly_the_keys_of_english(code: str) -> None:
    english = set(load_catalog(DEFAULT_LANGUAGE))
    other = set(load_catalog(code))
    assert english - other == set(), f"{code} is missing keys"
    assert other - english == set(), f"{code} has keys English does not"


@pytest.mark.parametrize("code", LANGUAGES)
def test_texts_are_not_empty_and_use_the_same_fields_as_english(code: str) -> None:
    english = load_catalog(DEFAULT_LANGUAGE)
    for key, text in load_catalog(code).items():
        assert text.strip(), f"{code}: {key} is empty"
        assert set(FIELD.findall(text)) == set(FIELD.findall(english[key])), f"{code}: {key}"


def test_every_language_has_a_name_to_show() -> None:
    assert set(LANGUAGE_NAMES) == set(LANGUAGES)


# -- the code and the files agree -----------------------------------------------------


def test_every_key_the_code_asks_for_exists() -> None:
    english = load_catalog(DEFAULT_LANGUAGE)
    used = re.findall(r"\btr\(\s*\"([a-z0-9_.]+)\"", _source_text())
    used += [
        f"{key}.{suffix}"
        for key in re.findall(r"\btr_plural\(\s*\"([a-z0-9_.]+)\"", _source_text())
        for suffix in ("one", "other")
    ]
    assert used, "the scan found nothing: the pattern is wrong"
    assert [key for key in used if key not in english] == []


def test_every_key_in_the_files_is_used_by_the_code() -> None:
    text = _source_text()
    unused = [
        key
        for key in load_catalog(DEFAULT_LANGUAGE)
        if not key.startswith(DYNAMIC_PREFIXES)
        and f'"{key.removesuffix(".one").removesuffix(".other")}"' not in text
    ]
    assert unused == []


def test_every_cheat_sheet_entry_and_section_is_translated() -> None:
    wanted = []
    for section in CHEAT_SHEET:
        wanted.append(f"cheat.section.{section.id}")
        for entry in section.entries:
            wanted.append(f"cheat.{entry.id}.name")
            if entry.has_note:
                wanted.append(f"cheat.{entry.id}.note")
    for code in LANGUAGES:
        assert [key for key in wanted if key not in load_catalog(code)] == [], code


def test_every_math_symbol_name_is_translated() -> None:
    for symbol in SymbolCatalog().list_all():
        slug = re.sub(r"[^a-z0-9]+", "_", symbol.name.lower()).strip("_")
        for code in LANGUAGES:
            assert f"symbol.{slug}" in load_catalog(code), (code, symbol.name)


# -- looking texts up -----------------------------------------------------------------


def test_english_is_the_default() -> None:
    assert current_language() == "en"
    assert tr("status.saved") == "Saved"


def test_changing_the_language_changes_the_texts() -> None:
    assert set_language("pt_BR") == "pt_BR"
    assert tr("status.saved") == "Salvo"
    set_language("de")
    assert tr("status.saved") == "Gespeichert"


def test_unknown_language_falls_back_to_english() -> None:
    assert set_language("xx") == "en"
    assert tr("status.saved") == "Saved"


def test_missing_key_shows_the_key_itself() -> None:
    assert tr("no.such.key") == "no.such.key"


def test_fields_are_filled_in() -> None:
    assert tr("main.error_rename", error="boom") == "Could not rename: boom"


def test_plural_follows_the_count() -> None:
    assert tr_plural("status.words", 1) == "1 word"
    assert tr_plural("status.words", 0) == "0 words"
    set_language("de")
    assert tr_plural("status.words", 2) == "2 Wörter"


def test_symbol_names_are_translated_with_english_as_fallback() -> None:
    set_language("es")
    assert tr_symbol("Square Root") == "Raíz cuadrada"
    assert tr_symbol("A Symbol Nobody Translated") == "A Symbol Nobody Translated"


# -- choosing the language ------------------------------------------------------------


@pytest.mark.parametrize(
    ("environment", "expected"),
    [
        ({"LANG": "pt_BR.UTF-8"}, "pt_BR"),
        ({"LANG": "pt_PT.UTF-8"}, "pt_BR"),  # the only Portuguese we have
        ({"LANG": "es_MX.UTF-8"}, "es"),
        ({"LANG": "de_AT.UTF-8"}, "de"),
        ({"LANG": "en_GB.UTF-8"}, "en"),
        ({"LANG": "fr_FR.UTF-8"}, "en"),
        ({"LANG": "C"}, "en"),
        ({}, "en"),
        ({"LANGUAGE": "fr:es", "LANG": "en_US.UTF-8"}, "es"),  # first one we support
        ({"LC_ALL": "de_DE.UTF-8", "LANG": "pt_BR.UTF-8"}, "de"),  # LC_ALL wins
    ],
)
def test_system_language_detection(environment: dict[str, str], expected: str) -> None:
    assert detect_system_language(environment) == expected


def test_the_setting_decides_the_language() -> None:
    assert resolve_language("de", {"LANG": "pt_BR.UTF-8"}) == "de"
    assert resolve_language("system", {"LANG": "pt_BR.UTF-8"}) == "pt_BR"
    assert resolve_language("klingon", {"LANG": "es_ES.UTF-8"}) == "es"
