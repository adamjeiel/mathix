# SPDX-License-Identifier: GPL-3.0-only
"""A damaged config file must never crash Mathix or give it absurd values (audit 3.1)."""

from __future__ import annotations

from pathlib import Path

import pytest

from mathix.platform import config


@pytest.fixture(autouse=True)
def _config_in_tmp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(config, "config_dir", lambda: tmp_path)
    return tmp_path


@pytest.mark.parametrize("content", ["[]", "42", '"text"', "null", "true"])
def test_json_that_is_not_an_object_gives_defaults(_config_in_tmp: Path, content: str) -> None:
    (_config_in_tmp / "config.json").write_text(content, encoding="utf-8")
    assert config.load_config()["autosave_interval_ms"] == 1000


@pytest.mark.parametrize("bad", [0, -5, 10**9, "fast", None, True, 1.5])
def test_autosave_interval_is_always_inside_the_limits(_config_in_tmp: Path, bad: object) -> None:
    (_config_in_tmp / "config.json").write_text(
        f'{{"autosave_interval_ms": {config.json.dumps(bad)}}}', encoding="utf-8"
    )
    assert 500 <= config.load_settings().autosave_interval_ms <= 10_000


def test_the_theme_is_a_real_setting_that_is_saved_and_validated(_config_in_tmp: Path) -> None:
    assert config.load_settings().theme == "system"
    config.save_config({"theme": "light"})
    assert config.load_settings().theme == "light"
    config.save_config({"theme": "purple"})  # not a known theme
    assert config.load_settings().theme == "system"
