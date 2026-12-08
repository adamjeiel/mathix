# SPDX-License-Identifier: GPL-3.0-only
"""Global configuration storage for Mathix.

This module manages a single JSON file that holds user preferences such as the
backup directory, autosave interval, and other application-wide
settings. It uses only the standard library (``json``) to avoid extra
dependencies.

The configuration file lives in the XDG config directory
(``platform.paths.config_dir()``) and is created on first write with sensible
defaults.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mathix.platform.atomic_write import atomic_write_text
from mathix.platform.paths import config_dir
from mathix.platform.settings import Settings, settings_from_dict, settings_to_dict

# Default configuration values. These are used when the config file does not
# exist yet or when a specific key is missing.
_DEFAULTS: dict[str, Any] = {
    "math_toolbar_hide_delay_ms": 2000,
    # Everything the Settings window edits (see platform/settings.py)
    **settings_to_dict(Settings()),
}

_CONFIG_FILE_NAME = "config.json"


def _config_path() -> Path:
    """Return the path to the global configuration file."""
    return config_dir() / _CONFIG_FILE_NAME


def load_config() -> dict[str, Any]:
    """Load the global configuration, falling back to defaults.

    Returns:
        A dictionary containing the merged configuration (defaults + user
        overrides). Missing keys are filled from ``_DEFAULTS``.
    """

    path = _config_path()
    if not path.exists():
        return _DEFAULTS.copy()

    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (json.JSONDecodeError, OSError):
        # Corrupted or unreadable config: start from defaults.
        return _DEFAULTS.copy()

    # Merge with defaults so new keys get sensible values automatically.
    if not isinstance(data, dict):  # valid JSON but not an object, e.g. [] or 42
        return _DEFAULTS.copy()
    merged = _DEFAULTS.copy()
    merged.update(data)
    return merged


def save_config(config: dict[str, Any]) -> None:
    """Save the global configuration atomically.

    Args:
        config: Complete configuration dictionary to persist. Only keys present
            in ``_DEFAULTS`` are stored; extra keys are ignored to keep the
            file clean.
    """

    # Filter to known keys so we don't persist typos or deprecated options.
    filtered = {k: config[k] for k in _DEFAULTS if k in config}

    # Ensure the config directory exists.
    config_dir().mkdir(parents=True, exist_ok=True)

    # Write atomically with stable key ordering for readable diffs.
    content = json.dumps(filtered, ensure_ascii=False, indent=2, sort_keys=True)
    atomic_write_text(_config_path(), content)


def get_config_value(key: str, default: Any = None) -> Any:
    """Convenience helper to read a single configuration value."""
    cfg = load_config()
    return cfg.get(key, default)


def set_config_value(key: str, value: Any) -> None:
    """Convenience helper to update a single configuration value."""
    cfg = load_config()
    if key in _DEFAULTS:
        cfg[key] = value
        save_config(cfg)


def load_settings() -> Settings:
    """Load the user's settings (always valid; missing or bad values use defaults)."""
    return settings_from_dict(load_config())


def save_settings(settings: Settings) -> None:
    """Save the user's settings, keeping the other keys of the config file."""
    config = load_config()
    config.update(settings_to_dict(settings))
    save_config(config)
