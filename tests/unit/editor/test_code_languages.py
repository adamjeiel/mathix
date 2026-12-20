# SPDX-License-Identifier: GPL-3.0-only
"""Colors for Python and C inside fenced code blocks (pure logic, no Qt)."""

from __future__ import annotations

import pytest

from mathix.editor.markdown.code_languages import (
    BUILTIN,
    COMMENT,
    KEYWORD,
    NUMBER,
    PYTHON,
    STRING,
    C,
    language_from_fence,
    scan_code_line,
)
from mathix.editor.markdown.highlighting import (
    IN_APOSTROPHE_BLOCK,
    IN_CODE_BLOCK,
    NORMAL,
    block_kind,
    scan_line,
)


def colored(text: str, language: int, sub: int = 0) -> tuple[list[tuple[str, str]], int]:
    """(covered text, style) pairs and the state left open: easier to read in assertions."""
    spans, new_sub = scan_code_line(text, language, sub)
    return [(text[start : start + length], style) for start, length, style in spans], new_sub


@pytest.mark.parametrize(
    ("fence", "language"),
    [
        ("```python", PYTHON),
        ("```Python", PYTHON),
        ("```py", PYTHON),
        ("``` python title", PYTHON),
        ("   ```c", C),
        ("```C", C),
        ("'''python", PYTHON),
        ("```", 0),
        ("```text", 0),
        ("```cpp", 0),  # only the languages that are really colored
        ("```javascript", 0),
        ("not a fence", 0),
    ],
)
def test_the_language_comes_from_the_word_after_the_fence(fence: str, language: int) -> None:
    assert language_from_fence(fence) == language


class TestPython:
    def test_keywords_builtins_numbers_and_comments(self) -> None:
        pairs, sub = colored("def f(n=3):  # hi", PYTHON)
        assert pairs == [("def", KEYWORD), ("3", NUMBER), ("# hi", COMMENT)]
        assert sub == 0
        assert colored("print(len(x))", PYTHON)[0] == [("print", BUILTIN), ("len", BUILTIN)]

    def test_a_hash_inside_a_string_is_not_a_comment(self) -> None:
        pairs, _ = colored('x = "a # b"  # real', PYTHON)
        assert pairs == [('"a # b"', STRING), ("# real", COMMENT)]

    def test_string_prefixes_and_escapes(self) -> None:
        pairs, _ = colored(r"""s = f"x{1}" + r'\d' + "a\"b" """, PYTHON)
        assert [text for text, _ in pairs] == ['f"x{1}"', "r'\\d'", '"a\\"b"']
        assert {style for _, style in pairs} == {STRING}

    def test_names_that_only_look_like_keywords_are_plain(self) -> None:
        # "match" and "case" are ordinary names in most programs, and "format" is not a prefix.
        assert colored("match = re.match(x)", PYTHON)[0] == []
        assert colored("iffy = classy", PYTHON)[0] == []

    def test_numbers(self) -> None:
        pairs, _ = colored("a = 1_000 + 0xFF + 1.5e3 + .5 + 2j", PYTHON)
        assert [text for text, style in pairs if style == NUMBER] == [
            "1_000",
            "0xFF",
            "1.5e3",
            ".5",
            "2j",
        ]
        assert colored("x1 = y2", PYTHON)[0] == []  # digits inside names are not numbers

    def test_triple_quoted_string_spans_lines(self) -> None:
        pairs, sub = colored('"""docstring', PYTHON)
        assert pairs == [('"""docstring', STRING)] and sub != 0
        pairs, sub2 = colored("still inside", PYTHON, sub)
        assert pairs == [("still inside", STRING)] and sub2 == sub
        pairs, sub3 = colored('end""" + x', PYTHON, sub2)
        assert pairs == [('end"""', STRING)] and sub3 == 0

    def test_the_two_triple_quotes_are_closed_by_their_own_kind(self) -> None:
        _, sub = colored("'''open", PYTHON)
        pairs, sub = colored('a """ b', PYTHON, sub)
        assert pairs == [('a """ b', STRING)] and sub != 0  # still open

    def test_an_unclosed_single_quote_ends_with_its_line(self) -> None:
        pairs, sub = colored("x = 'oops", PYTHON)
        assert pairs == [("'oops", STRING)] and sub == 0


class TestC:
    def test_include_directive_and_header(self) -> None:
        pairs, _ = colored("#include <stdio.h>", C)
        assert pairs == [("#include", KEYWORD), ("<stdio.h>", STRING)]
        assert colored('#include "mine.h"', C)[0] == [("#include", KEYWORD), ('"mine.h"', STRING)]
        assert colored("  #  define N 10", C)[0] == [("#  define", KEYWORD), ("10", NUMBER)]

    def test_keywords_types_numbers_and_comments(self) -> None:
        pairs, _ = colored("int main(void) { return 0; } // end", C)
        assert pairs == [
            ("int", BUILTIN),
            ("void", BUILTIN),
            ("return", KEYWORD),
            ("0", NUMBER),
            ("// end", COMMENT),
        ]

    def test_block_comment_on_one_line_and_across_lines(self) -> None:
        assert colored("a /* x */ b", C)[0] == [("/* x */", COMMENT)]
        pairs, sub = colored("/* open", C)
        assert pairs == [("/* open", COMMENT)] and sub != 0
        pairs, sub = colored("middle", C, sub)
        assert pairs == [("middle", COMMENT)] and sub != 0
        pairs, sub = colored("end */ int x = 10u;", C, sub)
        assert pairs == [("end */", COMMENT), ("int", BUILTIN), ("10u", NUMBER)] and sub == 0

    def test_strings_and_char_literals_with_escapes(self) -> None:
        pairs, _ = colored(r"""char c = '\''; char *s = "a\"b // not a comment";""", C)
        strings = [text for text, style in pairs if style == STRING]
        assert strings == [r"'\''", r'"a\"b // not a comment"']
        assert COMMENT not in {style for _, style in pairs}

    def test_a_hash_that_is_not_at_the_line_start_is_not_a_directive(self) -> None:
        assert colored("x = 1; #define", C)[0] == [("1", NUMBER)]


class TestInsideMarkdown:
    """The Markdown scanner carries the language and the open state from line to line."""

    def test_python_block_is_colored_until_the_closing_fence(self) -> None:
        spans, state = scan_line("```python", NORMAL)
        assert [s.style for s in spans] == ["code_block"] and block_kind(state) == IN_CODE_BLOCK
        spans, state = scan_line("def hello():", state)
        assert [s.style for s in spans] == ["code_block", KEYWORD]
        spans, state = scan_line("```", state)
        assert [s.style for s in spans] == ["code_block"] and state == NORMAL
        # After the block, normal Markdown is back.
        assert scan_line("# Title", state)[0][0].style == "h1"

    def test_a_triple_quoted_string_survives_the_lines_in_between(self) -> None:
        _, state = scan_line("```python", NORMAL)
        _, state = scan_line('"""', state)
        spans, state = scan_line("def not_code():", state)  # inside the string: no keyword
        assert [s.style for s in spans] == ["code_block", STRING]
        _, state = scan_line('"""', state)
        spans, _ = scan_line("def real():", state)
        assert KEYWORD in [s.style for s in spans]

    def test_c_comment_state_survives_the_lines_in_between(self) -> None:
        _, state = scan_line("```c", NORMAL)
        _, state = scan_line("/* start", state)
        spans, state = scan_line("int inside;", state)
        assert [s.style for s in spans] == ["code_block", COMMENT]
        spans, _ = scan_line("*/ return 1;", state)
        assert [s.style for s in spans][1:] == [COMMENT, KEYWORD, NUMBER]

    def test_the_closing_fence_ends_the_block_even_inside_a_string(self) -> None:
        _, state = scan_line("```python", NORMAL)
        _, state = scan_line('x = """never closed', state)
        _, state = scan_line("```", state)
        assert state == NORMAL

    def test_blocks_without_a_known_language_are_not_colored(self) -> None:
        for fence in ("```", "```text", "```cpp"):
            _, state = scan_line(fence, NORMAL)
            spans, _ = scan_line("def x(): return 1  # y", state)
            assert [s.style for s in spans] == ["code_block"], fence

    def test_apostrophe_fenced_block_with_a_language(self) -> None:
        _, state = scan_line("'''python", NORMAL)
        assert block_kind(state) == IN_APOSTROPHE_BLOCK
        spans, state = scan_line("return None", state)
        assert [s.style for s in spans] == ["code_block", KEYWORD, KEYWORD]
        assert scan_line("'''", state)[1] == NORMAL

    def test_markdown_marks_inside_code_are_not_interpreted(self) -> None:
        _, state = scan_line("```python", NORMAL)
        spans, _ = scan_line("x = **2**  # *not* bold", state)
        assert {s.style for s in spans} <= {"code_block", NUMBER, COMMENT}

    def test_every_span_stays_inside_its_line(self) -> None:
        _, state = scan_line("```c", NORMAL)
        for line in ("", "   ", 'char *s = "', "/* a", "*/", "#include <", "'", "x = 0x"):
            spans, state = scan_line(line, state)
            for span in spans:
                assert span.start >= 0 and span.start + span.length <= len(line), (line, span)


def test_the_colors_reach_the_editor_widget() -> None:
    """In the real editor, a keyword in a python block really gets the keyword color."""
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    from mathix.editor.widgets import MarkdownEditor

    QApplication.instance() or QApplication([])
    editor = MarkdownEditor()
    editor.setPlainText('```python\ndef f(): return "x"  # note\n```\n\ndef g(): pass')
    palette = editor.editor_colors

    def color_of(line: int, word: str) -> str:
        """Foreground color the editor draws ``word`` with on the given line."""
        block = editor.document().findBlockByNumber(line)
        start = block.text().index(word)
        for fmt_range in block.layout().formats():
            if fmt_range.start <= start < fmt_range.start + fmt_range.length:
                return fmt_range.format.foreground().color().name()
        return ""

    assert color_of(1, "def") == palette.link  # keyword
    assert color_of(1, '"x"') == palette.list_marker  # string
    assert color_of(1, "# note") == palette.marker  # comment
    assert color_of(4, "def") == ""  # outside the block: not code, not colored
    editor.deleteLater()
