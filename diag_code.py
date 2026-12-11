"""Diagnostic: shows what the highlighter really gives to code. Run in the repo folder:
    QT_QPA_PLATFORM=offscreen python diag_code.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "src"))
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import QApplication

app = QApplication([])
from mathix.editor.markdown.highlighting import scan_line
from mathix.editor.palette import GRUVBOX_DARK
from mathix.editor.widgets.highlighter import MarkdownHighlighter, _mono_family

text = "texto `inline` fim\n```python\nx = 1\n```\n> citacao\n"
doc = QTextDocument()
hl = MarkdownHighlighter(doc, GRUVBOX_DARK)
doc.setPlainText(text)
hl.rehighlight()  # the Qt highlighter only runs later, in the event loop
app.processEvents()
print("mono family:", _mono_family())
state = 0
for line in text.split("\n"):
    spans, state = scan_line(line, state)
    print(repr(line), [(s.style, s.start, s.length) for s in spans], "state", state)
block = doc.firstBlock()
while block.isValid():
    lay = block.layout()
    ranges = lay.formats() if hasattr(lay, "formats") else lay.additionalFormats()
    print("block", block.blockNumber(), "ranges:", len(ranges))
    for fr in ranges:
        f = fr.format
        print(block.blockNumber(), fr.start, fr.length, "fg", f.foreground().color().name(),
              "bg", f.background().color().name(), "fam", f.fontFamilies(), "size", f.fontPointSize())
    block = block.next()
