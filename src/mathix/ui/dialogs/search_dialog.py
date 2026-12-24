# SPDX-License-Identifier: GPL-3.0-only
"""Search in all notes (Ctrl+Shift+F).

A window that stays open next to the editor: type, results appear as the search reads the
notes (in a background thread, so typing never waits), double-click or Enter opens the note at
that line. The matching rules are in ``mathix.core.search``.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from mathix.core.search import DEFAULT_LIMIT, SearchHit, query_terms, search_notes
from mathix.i18n import tr
from mathix.ui.widgets.empty_state import EmptyState
from mathix.ui.widgets.motion import fade_window_in
from mathix.ui.widgets.spinner import Spinner

_BATCH = 25  # results sent to the window at a time
_TYPING_PAUSE_MS = 250  # wait for the user to stop typing before searching
_PATH_ROLE = Qt.ItemDataRole.UserRole
_LINE_ROLE = Qt.ItemDataRole.UserRole + 1


class _SearchThread(QThread):
    """Reads the notes off the window's thread and sends the matches in small batches."""

    found = Signal(list)  # list of SearchHit

    def __init__(self, root: Path, query: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._root, self._query = root, query
        self._cancelled = False
        self.truncated = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        batch: list[SearchHit] = []
        total = 0
        for hit in search_notes(self._root, self._query, is_cancelled=lambda: self._cancelled):
            batch.append(hit)
            total += 1
            if len(batch) >= _BATCH:
                self.found.emit(batch)
                batch = []
        if batch and not self._cancelled:
            self.found.emit(batch)
        self.truncated = total >= DEFAULT_LIMIT


class SearchDialog(QDialog):
    """Type a query, see the matching lines of every note, open one."""

    open_requested = Signal(str, int)  # note path, line number (0 = just open the note)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the search box, the result list and the typing delay."""
        super().__init__(parent)
        self.setWindowTitle(tr("search.title"))
        self.resize(640, 480)
        self._root: Path | None = None
        self._thread: _SearchThread | None = None
        self._count = 0

        self._input = QLineEdit()
        self._input.setPlaceholderText(tr("search.placeholder"))
        self._input.setClearButtonEnabled(True)
        self._status = QLabel("")
        self._status.setObjectName("settingsHint")
        self._spinner = Spinner()
        self._spinner.hide()
        self._results = QListWidget()
        self._results.setWordWrap(True)
        self._results.setUniformItemSizes(False)
        # Under the status line: the results, or a friendly card when there are none.
        self._card = EmptyState(tr("search.empty_title"), tr("search.hint"), elevated=False)
        self._body = QStackedWidget()
        self._body.addWidget(self._results)
        self._body.addWidget(self._card)
        self._body.setCurrentWidget(self._card)

        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        status_row.addWidget(self._spinner)
        status_row.addWidget(self._status, 1)
        layout = QVBoxLayout(self)
        layout.addWidget(self._input)
        layout.addLayout(status_row)
        layout.addWidget(self._body, 1)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(_TYPING_PAUSE_MS)
        self._timer.timeout.connect(self._start_search)
        self._input.textChanged.connect(lambda _text: self._timer.start())
        self._input.returnPressed.connect(self._open_first_or_current)
        self._results.itemActivated.connect(self._open_item)
        self._results.itemDoubleClicked.connect(self._open_item)

    def open_for(self, root: Path, initial: str = "") -> None:
        """Show the window for the library at ``root``, optionally with a first query."""
        changed_library = root != self._root
        self._root = root
        if initial:
            self._input.setText(initial)
        elif changed_library:
            self._input.clear()
            self._results.clear()
            self._status.clear()
            self._show_card(tr("search.empty_title"), tr("search.hint"))
        self.show()
        self.raise_()
        self.activateWindow()
        self._input.setFocus()
        self._input.selectAll()
        if initial:
            self._start_search()

    def _stop_thread(self) -> None:
        thread = self._thread
        if thread is not None:
            thread.cancel()
            thread.wait(3000)
            thread.deleteLater()
            self._thread = None

    def _start_search(self) -> None:
        self._stop_thread()
        self._results.clear()
        self._count = 0
        root, query = self._root, self._input.text()
        if root is None or not query_terms(query):
            self._status.setText(tr("search.hint") if query.strip() else "")
            self._spinner.hide()
            self._show_card(tr("search.empty_title"), tr("search.hint"))
            return
        self._status.setText(tr("search.searching"))
        self._spinner.show()
        self._body.setCurrentWidget(self._results)
        thread = _SearchThread(root, query, self)
        thread.found.connect(self._add_hits)
        thread.finished.connect(self._finished)
        self._thread = thread
        thread.start()

    def _add_hits(self, hits: list[SearchHit]) -> None:
        if self._root is None:
            return
        for hit in hits:
            relative = hit.path.relative_to(self._root).as_posix()
            where = relative if hit.line == 0 else f"{relative}:{hit.line}"
            item = QListWidgetItem(f"{where}\n{hit.text}" if hit.line else where)
            item.setData(_PATH_ROLE, str(hit.path))
            item.setData(_LINE_ROLE, hit.line)
            self._results.addItem(item)
        self._count += len(hits)
        if self._results.currentRow() < 0 and self._results.count():
            self._results.setCurrentRow(0)

    def _finished(self) -> None:
        thread = self._thread
        if thread is None or thread.isRunning():
            return
        self._spinner.hide()
        if self._count == 0:
            self._status.setText(tr("search.none"))
            self._show_card(tr("search.none"), tr("search.none_hint"))
        elif thread.truncated:
            self._status.setText(tr("search.more", count=self._count))
        else:
            self._status.setText(tr("search.count", count=self._count))

    def _show_card(self, title: str, hint: str) -> None:
        self._card.set_texts(title, hint)
        self._body.setCurrentWidget(self._card)

    def showEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        super().showEvent(event)
        fade_window_in(self)

    def _open_item(self, item: QListWidgetItem) -> None:
        self.open_requested.emit(str(item.data(_PATH_ROLE)), int(item.data(_LINE_ROLE)))

    def _open_first_or_current(self) -> None:
        item = self._results.currentItem() or (
            self._results.item(0) if self._results.count() else None
        )
        if item is not None:
            self._open_item(item)

    def keyPressEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        """Up/Down move through the results while the cursor stays in the text box."""
        if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up) and self._results.count():
            step = 1 if event.key() == Qt.Key.Key_Down else -1
            row = min(max(self._results.currentRow() + step, 0), self._results.count() - 1)
            self._results.setCurrentRow(row)
            return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        self._timer.stop()
        self._stop_thread()
        super().closeEvent(event)
