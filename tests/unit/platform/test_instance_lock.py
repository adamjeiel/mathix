# SPDX-License-Identifier: GPL-3.0-only
"""Only one Mathix may use the same configuration at a time (audit 3.4)."""

from __future__ import annotations

from pathlib import Path

from mathix.platform.instance_lock import InstanceLock


def test_second_instance_cannot_take_the_lock(tmp_path: Path) -> None:
    first = InstanceLock(tmp_path / "mathix.lock")
    second = InstanceLock(tmp_path / "mathix.lock")
    assert first.acquire() is True
    assert second.acquire() is False
    first.release()


def test_lock_can_be_taken_again_after_release(tmp_path: Path) -> None:
    first = InstanceLock(tmp_path / "mathix.lock")
    assert first.acquire() is True
    first.release()
    assert InstanceLock(tmp_path / "mathix.lock").acquire() is True


def test_a_leftover_lock_file_does_not_block(tmp_path: Path) -> None:
    path = tmp_path / "mathix.lock"
    path.write_text("99999", encoding="utf-8")  # left by a process that died
    assert InstanceLock(path).acquire() is True


def test_acquire_creates_the_folder(tmp_path: Path) -> None:
    lock = InstanceLock(tmp_path / "new" / "dir" / "mathix.lock")
    assert lock.acquire() is True
    lock.release()


def test_release_without_acquire_is_harmless(tmp_path: Path) -> None:
    InstanceLock(tmp_path / "mathix.lock").release()
