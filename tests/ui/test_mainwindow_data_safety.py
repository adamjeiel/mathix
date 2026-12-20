# SPDX-License-Identifier: GPL-3.0-only
"""The main window must not discard unsaved text (audit 1.1)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication, QMessageBox

from mathix.platform.text_file import TextFormat
from mathix.ui.windows.main_window import MainWindow, UnsavedChoice


class FakeAutosave:
    """Stands in for AutosaveService: the test decides whether the flush works."""

    def __init__(self, *, dirty: bool, flush_ok: bool) -> None:
        self.is_dirty = dirty
        self.flush_ok = flush_ok
        self.pending_content: str | None = "unsaved text" if dirty else None
        self.text_format = TextFormat()
        self.calls: list[Any] = []

    def save_immediately(self) -> bool:
        self.calls.append("save")
        if self.flush_ok:
            self.is_dirty = False
        return self.flush_ok

    def set_target(self, path: Path | None, text_format: TextFormat | None = None) -> bool:
        self.calls.append(("target", path, text_format))
        return True

    def discard_pending(self) -> None:
        self.calls.append("discard")
        self.is_dirty = False
        self.pending_content = None


class FakeEditor:
    def __init__(self) -> None:
        self.texts: list[str] = []

    def setPlainText(self, text: str) -> None:
        self.texts.append(text)

    def setReadOnly(self, value: bool) -> None:
        self.read_only = value


@pytest.fixture
def window() -> Iterator[MainWindow]:
    QApplication.instance() or QApplication([])
    instance = MainWindow()
    real_editor, real_autosave = instance.editor, instance._autosave
    yield instance
    # The tests swap the editor and autosave for fakes. The window's own timers (the word
    # count, backups) would still fire later, in the middle of OTHER tests, and fail on the
    # fakes. So put the real objects back, stop the timers and destroy the window right here.
    instance.editor = real_editor
    instance._autosave = real_autosave
    instance._words_timer.stop()
    instance._backup_timer.stop()
    instance.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def _attach(window: MainWindow, autosave: FakeAutosave, current: Path) -> FakeEditor:
    editor = FakeEditor()
    window._autosave = autosave  # type: ignore[assignment]
    window.editor = editor  # type: ignore[assignment]
    window._current_note_path = current
    return editor


def test_open_file_keeps_the_current_note_when_the_flush_fails(
    window: MainWindow, tmp_path: Path
) -> None:
    current, other = tmp_path / "current.md", tmp_path / "other.md"
    current.write_text("current\n")
    other.write_text("other\n")
    autosave = FakeAutosave(dirty=True, flush_ok=False)
    editor = _attach(window, autosave, current)

    window._open_file(str(other))

    assert window._current_note_path == current
    assert editor.texts == []  # the editor still shows the current note
    assert autosave.calls == ["save"]  # no target change


def test_open_file_switches_after_a_good_flush(window: MainWindow, tmp_path: Path) -> None:
    current, other = tmp_path / "current.md", tmp_path / "other.md"
    other.write_text("other\n")
    autosave = FakeAutosave(dirty=True, flush_ok=True)
    editor = _attach(window, autosave, current)

    window._open_file(str(other))

    assert window._current_note_path == other
    assert editor.texts == ["other\n"]


def test_open_file_gives_the_editor_lf_and_autosave_the_real_format(
    window: MainWindow, tmp_path: Path
) -> None:
    current, other = tmp_path / "current.md", tmp_path / "other.md"
    other.write_bytes(b"a\r\nb\r\n")
    autosave = FakeAutosave(dirty=False, flush_ok=True)
    editor = _attach(window, autosave, current)

    window._open_file(str(other))

    assert editor.texts == ["a\nb\n"]
    target_calls = [c for c in autosave.calls if isinstance(c, tuple) and c[1] == other]
    assert target_calls[-1][2] == TextFormat(newline="\r\n", bom=False)


def test_rename_is_cancelled_when_the_flush_fails(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    current = tmp_path / "current.md"
    current.write_text("current\n")
    autosave = FakeAutosave(dirty=True, flush_ok=False)
    _attach(window, autosave, current)
    monkeypatch.setattr(window, "_library_root", lambda: tmp_path)
    monkeypatch.setattr(window, "_ask_name", lambda *a, **k: "renamed")

    window._rename_entry(str(current))

    assert current.exists()
    assert not (tmp_path / "renamed.md").exists()
    assert window._current_note_path == current


def test_delete_is_cancelled_when_the_flush_fails(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    current = tmp_path / "current.md"
    current.write_text("current\n")
    autosave = FakeAutosave(dirty=True, flush_ok=False)
    _attach(window, autosave, current)
    trashed: list[str] = []
    monkeypatch.setattr(window, "_library_root", lambda: tmp_path)
    monkeypatch.setattr(
        QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
    )

    def fake_trash(path: str) -> bool:
        trashed.append(path)
        return True

    monkeypatch.setattr(MainWindow, "_move_to_trash", staticmethod(fake_trash))

    window._delete_entry(str(current))

    assert trashed == []
    assert current.exists()
    assert window._current_note_path == current
    assert ("target", None, None) not in autosave.calls


def test_nothing_to_save_means_the_window_may_close(window: MainWindow, tmp_path: Path) -> None:
    _attach(window, FakeAutosave(dirty=False, flush_ok=True), tmp_path / "n.md")
    assert window._may_close() is True


def test_a_good_flush_lets_the_window_close_without_asking(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _attach(window, FakeAutosave(dirty=True, flush_ok=True), tmp_path / "n.md")
    monkeypatch.setattr(window, "_ask_unsaved_choice", pytest.fail)
    assert window._may_close() is True


@pytest.mark.parametrize(
    ("choice", "may_close"),
    [(UnsavedChoice.CANCEL, False), (UnsavedChoice.DISCARD, True)],
)
def test_failed_flush_asks_and_obeys(
    window: MainWindow,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    choice: UnsavedChoice,
    may_close: bool,
) -> None:
    _attach(window, FakeAutosave(dirty=True, flush_ok=False), tmp_path / "n.md")
    monkeypatch.setattr(window, "_ask_unsaved_choice", lambda name, error: choice)
    assert window._may_close() is may_close


def test_save_a_copy_writes_the_text_and_then_closes(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    note = tmp_path / "n.md"
    autosave = FakeAutosave(dirty=True, flush_ok=False)
    _attach(window, autosave, note)
    monkeypatch.setattr(window, "_ask_unsaved_choice", lambda name, error: UnsavedChoice.COPY)

    assert window._may_close() is True

    copies = [p for p in tmp_path.glob("n (*).md")]
    assert len(copies) == 1
    assert copies[0].read_text() == "unsaved text"
    assert "discard" in autosave.calls


def test_try_again_saves_when_the_second_attempt_works(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    autosave = FakeAutosave(dirty=True, flush_ok=False)
    _attach(window, autosave, tmp_path / "n.md")

    def retry(name: str, error: str) -> UnsavedChoice:
        autosave.flush_ok = True  # the disk problem went away
        return UnsavedChoice.RETRY

    monkeypatch.setattr(window, "_ask_unsaved_choice", retry)

    assert window._may_close() is True
    assert autosave.calls.count("save") == 2


def test_close_event_is_ignored_when_the_text_could_not_be_saved(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _attach(window, FakeAutosave(dirty=True, flush_ok=False), tmp_path / "n.md")
    monkeypatch.setattr(window, "_ask_unsaved_choice", lambda name, error: UnsavedChoice.CANCEL)
    event = QCloseEvent()

    window.closeEvent(event)

    assert not event.isAccepted()


# --- audit 5.1: symbols from the toolbar -------------------------------------------


class SnippetEditor(FakeEditor):
    """Records what the window asks the editor to insert."""

    def __init__(self, selected: str = "") -> None:
        super().__init__()
        self.selected = selected
        self.calls: list[tuple[str, int, bool]] = []
        self.read_only = False

    def selected_text(self) -> str:
        return self.selected

    def insert_snippet(
        self, text: str, *, cursor_back: int = 0, replace_selection: bool = False
    ) -> None:
        self.calls.append((text, cursor_back, replace_selection))

    def setReadOnly(self, value: bool) -> None:
        self.read_only = value


def _symbol(snippet: str, offset: int) -> object:
    from mathix.math.symbols import MathSymbol, SymbolCategory

    return MathSymbol.create(
        name="test",
        latex_snippet=snippet,
        category=SymbolCategory.CALCULUS,
        display_label="t",
        cursor_offset=offset,
    )


def test_5_1_cursor_goes_into_the_first_slot(window: MainWindow) -> None:
    editor = SnippetEditor()
    window.editor = editor  # type: ignore[assignment]
    window._insert_symbol(_symbol("\\frac{}{}", -3))  # type: ignore[arg-type]
    assert editor.calls == [("\\frac{}{}", 3, False)]


def test_5_1_selection_goes_inside_the_braces(window: MainWindow) -> None:
    editor = SnippetEditor(selected="x+1")
    window.editor = editor  # type: ignore[assignment]
    window._insert_symbol(_symbol("\\sqrt{}", -1))  # type: ignore[arg-type]
    assert editor.calls == [("\\sqrt{x+1}", 0, True)]


def test_5_1_a_symbol_without_slots_keeps_the_selection(window: MainWindow) -> None:
    editor = SnippetEditor(selected="word")
    window.editor = editor  # type: ignore[assignment]
    window._insert_symbol(_symbol("\\alpha", 0))  # type: ignore[arg-type]
    assert editor.calls == [("\\alpha", 0, False)]


# --- audit 5.3: a note that is a symlink is read-only, warned once ----------------


def test_5_3_symlink_note_is_read_only_and_not_attached_to_autosave(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real, link = tmp_path / "real.md", tmp_path / "link.md"
    real.write_text("hello\n")
    link.symlink_to(real)
    autosave = FakeAutosave(dirty=False, flush_ok=True)
    editor = SnippetEditor()
    window._autosave = autosave  # type: ignore[assignment]
    window.editor = editor  # type: ignore[assignment]
    shown: list[str] = []
    monkeypatch.setattr(
        QMessageBox, "information", staticmethod(lambda *a, **k: shown.append(a[1]))
    )

    window._open_file(str(link))
    window._open_file(str(link))  # opening it again must not warn again

    assert editor.read_only is True
    assert len(shown) == 1
    targets = [c[1] for c in autosave.calls if isinstance(c, tuple)]
    assert link not in targets


def test_5_3_a_normal_note_after_a_symlink_is_editable_again(
    window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real, link, other = tmp_path / "real.md", tmp_path / "link.md", tmp_path / "other.md"
    real.write_text("a\n")
    other.write_text("b\n")
    link.symlink_to(real)
    editor = SnippetEditor()
    window._autosave = FakeAutosave(dirty=False, flush_ok=True)  # type: ignore[assignment]
    window.editor = editor  # type: ignore[assignment]
    monkeypatch.setattr(QMessageBox, "information", staticmethod(lambda *a, **k: None))
    window._open_file(str(link))
    window._open_file(str(other))
    assert editor.read_only is False
