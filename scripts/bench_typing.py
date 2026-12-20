# SPDX-License-Identifier: GPL-3.0-only
"""Measure how long typing takes in a big note (audit 5.7). Needs PySide6.

Usage:  QT_QPA_PLATFORM=offscreen python scripts/bench_typing.py [lines]

It builds a note of ``lines`` lines (default 5000) with headings, bold, formulas and code,
types 200 characters in the middle and prints the average time per keystroke. Run it before
and after a change to compare (same machine, same note).
"""

from __future__ import annotations

import statistics
import sys
import time

from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication

from mathix.editor.widgets import MarkdownEditor

SAMPLE = [
    "# Heading {n}",
    "Some **bold** and *italic* text with $x^2 + y^2 = z^2$ in line {n}.",
    "- list item with `code` and a [link](https://example.org)",
    "$$\\int_0^1 x\\,dx = \\frac12$$",
    "",
]


def main() -> None:
    lines = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    app = QApplication.instance() or QApplication([])
    editor = MarkdownEditor()
    editor.resize(900, 700)
    editor.show()
    text = "\n".join(SAMPLE[i % len(SAMPLE)].format(n=i) for i in range(lines))
    editor.setPlainText(text)
    app.processEvents()

    cursor = editor.textCursor()
    cursor.setPosition(len(text) // 2)
    editor.setTextCursor(cursor)
    timings = []
    for _ in range(200):
        start = time.perf_counter()
        editor.textCursor().insertText("a")
        app.processEvents()
        timings.append((time.perf_counter() - start) * 1000)
    print(
        f"{lines} lines: {statistics.mean(timings):.2f} ms per keystroke "
        f"(median {statistics.median(timings):.2f}, worst {max(timings):.2f})"
    )
    cursor = editor.textCursor()
    cursor.movePosition(QTextCursor.MoveOperation.End)


if __name__ == "__main__":
    main()
