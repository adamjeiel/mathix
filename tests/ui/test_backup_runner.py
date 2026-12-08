# SPDX-License-Identifier: GPL-3.0-only
"""The background backup runs off the GUI thread and reports back (audit 2.6)."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from mathix.platform.backup import BackupOutcome, list_backups
from mathix.ui.backup_runner import BackupRunner


@pytest.fixture
def app() -> QCoreApplication:
    return QApplication.instance() or QApplication([])


def _wait_for(runner: BackupRunner, outcomes: list[BackupOutcome]) -> None:
    loop = QEventLoop()
    runner.finished.connect(lambda _o: loop.quit())
    QTimer.singleShot(10_000, loop.quit)
    loop.exec()
    assert outcomes, "the backup did not finish in time"


def test_backup_runs_in_background_and_reports(app: QCoreApplication, tmp_path: Path) -> None:
    library = tmp_path / "lib"
    library.mkdir()
    (library / "a.md").write_text("# A", encoding="utf-8")
    runner = BackupRunner()
    outcomes: list[BackupOutcome] = []
    runner.finished.connect(outcomes.append)

    assert runner.start(library, tmp_path / "backups", 5) is True
    assert runner.running is True
    _wait_for(runner, outcomes)

    assert outcomes[0].ok and outcomes[0].created is not None
    assert runner.running is False
    assert len(list_backups(outcomes[0].created.parent)) == 1


def test_second_request_is_skipped_while_one_is_running(
    app: QCoreApplication, tmp_path: Path
) -> None:
    library = tmp_path / "lib"
    library.mkdir()
    (library / "a.md").write_text("# A", encoding="utf-8")
    runner = BackupRunner()
    outcomes: list[BackupOutcome] = []
    runner.finished.connect(outcomes.append)

    assert runner.start(library, tmp_path / "backups", 5) is True
    assert runner.start(library, tmp_path / "backups", 5) is False
    _wait_for(runner, outcomes)


def test_failure_is_reported_not_raised(app: QCoreApplication, tmp_path: Path) -> None:
    library = tmp_path / "lib"
    library.mkdir()
    (library / "a.md").write_text("# A", encoding="utf-8")
    blocker = tmp_path / "file"
    blocker.write_text("in the way", encoding="utf-8")
    runner = BackupRunner()
    outcomes: list[BackupOutcome] = []
    runner.finished.connect(outcomes.append)

    runner.start(library, blocker, 5)
    _wait_for(runner, outcomes)

    assert outcomes[0].ok is False
