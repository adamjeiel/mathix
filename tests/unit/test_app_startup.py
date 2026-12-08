# SPDX-License-Identifier: GPL-3.0-only
"""Startup problems must be visible, not silent (audit 3.3)."""

from __future__ import annotations

import sys

import pytest

from mathix import app


def _block_qt(monkeypatch: pytest.MonkeyPatch) -> None:
    # A None entry in sys.modules makes "import PySide6.QtWidgets" raise ImportError.
    monkeypatch.setitem(sys.modules, "PySide6.QtWidgets", None)


def test_missing_gui_library_is_an_error_not_a_success(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _block_qt(monkeypatch)
    code = app.main(argv=["mathix"])
    assert code != 0
    assert capsys.readouterr().err.strip()  # something was said, on stderr


def test_missing_gui_library_message_goes_to_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _block_qt(monkeypatch)
    app.main(argv=["mathix"])
    assert "GUI" in capsys.readouterr().err


def test_normal_start_does_not_print_the_development_status(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _block_qt(monkeypatch)
    app.main(argv=["mathix"])
    assert "development status" not in capsys.readouterr().out


def test_report_startup_error_without_a_qt_app_uses_stderr_and_the_log(
    capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    app.report_startup_error(RuntimeError("boom"), qt_app=None)
    assert "boom" in capsys.readouterr().err
    assert any("boom" in record.getMessage() or record.exc_info for record in caplog.records)
