# SPDX-License-Identifier: GPL-3.0-only
"""Windows behaviour that can be checked on any system: paths, the lock and the CLI."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from mathix import app
from mathix.platform import instance_lock, paths


@pytest.fixture
def windows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Pretend to be on Windows with ``APPDATA`` and ``LOCALAPPDATA`` inside ``tmp_path``."""
    for name in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(paths, "_is_windows", lambda: True)
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    return tmp_path


def test_windows_config_lives_in_appdata(windows: Path) -> None:
    assert paths.config_dir() == windows / "Roaming" / "mathix"


def test_windows_data_cache_and_state_live_in_localappdata(windows: Path) -> None:
    local = windows / "Local" / "mathix"
    assert paths.data_dir() == local
    assert paths.cache_dir() == local / "cache"
    assert paths.state_dir() == local / "state"
    assert paths.logs_dir() == local / "state" / "logs"


def test_windows_without_the_variables_uses_the_home_folder(
    windows: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("APPDATA")
    monkeypatch.delenv("LOCALAPPDATA")
    assert paths.config_dir() == Path.home() / "AppData" / "Roaming" / "mathix"
    assert paths.data_dir() == Path.home() / "AppData" / "Local" / "mathix"


def test_an_explicit_xdg_variable_still_wins_on_windows(
    windows: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(windows / "custom"))
    assert paths.config_dir() == windows / "custom" / "mathix"


def test_a_relative_appdata_is_ignored(windows: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APPDATA", "relative/folder")
    assert paths.config_dir() == Path.home() / "AppData" / "Roaming" / "mathix"


class _FakeMsvcrt:
    """Stands in for ``msvcrt``: ``locking`` fails while ``busy`` is true."""

    LK_NBLCK = 2

    def __init__(self) -> None:
        self.busy = False
        self.calls: list[tuple[int, int]] = []

    def locking(self, fd: int, mode: int, size: int) -> None:
        self.calls.append((mode, size))
        if self.busy:
            raise PermissionError("locked by another process")


@pytest.fixture
def fake_msvcrt(monkeypatch: pytest.MonkeyPatch) -> _FakeMsvcrt:
    fake = _FakeMsvcrt()
    monkeypatch.setattr(instance_lock, "fcntl", None)
    monkeypatch.setattr(instance_lock, "msvcrt", fake)
    return fake


def test_windows_lock_is_taken_with_one_non_blocking_byte(
    tmp_path: Path, fake_msvcrt: _FakeMsvcrt
) -> None:
    lock = instance_lock.InstanceLock(tmp_path / "mathix.lock")
    assert lock.acquire() is True
    assert fake_msvcrt.calls == [(fake_msvcrt.LK_NBLCK, 1)]
    lock.release()


def test_windows_lock_reports_another_running_copy(
    tmp_path: Path, fake_msvcrt: _FakeMsvcrt
) -> None:
    fake_msvcrt.busy = True
    assert instance_lock.InstanceLock(tmp_path / "mathix.lock").acquire() is False


def test_lock_does_nothing_where_no_system_lock_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(instance_lock, "fcntl", None)
    monkeypatch.setattr(instance_lock, "msvcrt", None)
    assert instance_lock.InstanceLock(tmp_path / "mathix.lock").acquire() is True


@pytest.mark.parametrize("option", ["--install-desktop", "--uninstall-desktop"])
def test_menu_entry_options_say_they_are_linux_only(
    option: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(app, "sys", SimpleNamespace(platform="win32", stderr=None))
    assert app.main(argv=["mathix", option]) == 1
    assert "Linux feature" in capsys.readouterr().out
