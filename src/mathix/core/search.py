# SPDX-License-Identifier: GPL-3.0-only
"""Search the text of every note in a library (no Qt, no index).

The search reads the notes straight from disk each time. That is simple and always up to
date, and for a few thousand notes it takes well under a second. If a library ever grows so
big that this is slow, an index can be added behind ``search_notes`` without changing callers.

How a query matches:
- Case and accents are ignored: ``calculo`` finds ``Cálculo``.
- Several words must all be on the same line (in any order).
- A note whose file name matches is listed too, before its text matches (``line == 0``).
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from mathix.platform.backup import iter_notes
from mathix.platform.text_file import read_text_file

MIN_QUERY_LENGTH = 2
DEFAULT_LIMIT = 300  # stop after this many results: more is not readable anyway
MAX_NOTE_BYTES = 2 * 1024 * 1024  # larger files are skipped (a note is never this big)
SNIPPET_WIDTH = 160


@dataclass(frozen=True, slots=True)
class SearchHit:
    """One result: a note, a line in it and the text to show."""

    path: Path
    line: int  # 1-based line number; 0 when only the file name matched
    text: str  # the line, shortened around the match
    start: int  # where the first match begins inside ``text``
    end: int  # where it ends (exclusive)


def fold(text: str) -> str:
    """Lower case and drop accents, keeping the same length so positions still line up."""
    out: list[str] = []
    for char in text:
        base = unicodedata.normalize("NFD", char)[0].lower()
        out.append(base if len(base) == 1 else char)
    return "".join(out)


def query_terms(query: str) -> list[str]:
    """The folded words of a query ([] if it is too short to search)."""
    terms = fold(query.strip()).split()
    if not terms or len("".join(terms)) < MIN_QUERY_LENGTH:
        return []
    return terms


def _first_match(folded_line: str, terms: list[str]) -> tuple[int, int] | None:
    """Where the first term sits in the line, if every term is in it."""
    positions = []
    for term in terms:
        index = folded_line.find(term)
        if index == -1:
            return None
        positions.append((index, index + len(term)))
    return min(positions)


def _snippet(line: str, start: int, end: int) -> tuple[str, int, int]:
    """The line shortened to about ``SNIPPET_WIDTH`` characters around the match."""
    line = line.rstrip()
    stripped = line.lstrip()
    shift = len(line) - len(stripped)
    start, end = start - shift, end - shift
    line = stripped
    if len(line) <= SNIPPET_WIDTH:
        return line, start, end
    begin = max(0, min(start - SNIPPET_WIDTH // 3, len(line) - SNIPPET_WIDTH))
    piece = line[begin : begin + SNIPPET_WIDTH]
    prefix = "… " if begin > 0 else ""
    suffix = " …" if begin + SNIPPET_WIDTH < len(line) else ""
    offset = len(prefix) - begin
    return prefix + piece + suffix, start + offset, min(end + offset, len(prefix + piece))


def search_text(path: Path, text: str, terms: list[str]) -> Iterator[SearchHit]:
    """Every line of ``text`` that has all the terms."""
    for number, line in enumerate(text.split("\n"), start=1):
        found = _first_match(fold(line), terms)
        if found is not None:
            shown, start, end = _snippet(line, *found)
            yield SearchHit(path, number, shown, start, end)


def search_notes(
    root: Path,
    query: str,
    *,
    limit: int = DEFAULT_LIMIT,
    is_cancelled: Callable[[], bool] = lambda: False,
) -> Iterator[SearchHit]:
    """Yield the matches of ``query`` in the notes of the library at ``root``.

    Notes come in path order. Stops after ``limit`` results or as soon as ``is_cancelled()``
    is true (checked for every note), so a new query can replace a running one quickly.
    """
    terms = query_terms(query)
    if not terms:
        return
    count = 0
    for path in iter_notes(root):
        if is_cancelled() or count >= limit:
            return
        relative = path.relative_to(root).as_posix()
        name_match = _first_match(fold(relative), terms)
        if name_match is not None:
            yield SearchHit(path, 0, relative, *name_match)
            count += 1
        try:
            if path.stat().st_size > MAX_NOTE_BYTES:
                continue
            text, _ = read_text_file(path)
        except (OSError, UnicodeDecodeError):
            continue
        for hit in search_text(path, text, terms):
            if count >= limit:
                return
            yield hit
            count += 1
