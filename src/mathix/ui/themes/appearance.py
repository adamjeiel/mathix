# SPDX-License-Identifier: GPL-3.0-only
"""The appearance file: every color, font and title size in one text file you can edit (no Qt).

The file is ``appearance.toml`` in Mathix's config folder (``~/.config/mathix`` on Linux). It
lists every value with its default and a comment, so changing the look is: open the file,
change a color, save. Mathix reads it again by itself when it is saved. A line you delete goes
back to its default, and a wrong value is ignored (with a warning) instead of breaking the app.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, fields, replace
from pathlib import Path
from typing import Any

from mathix.editor.palette import GRUVBOX_DARK, GRUVBOX_LIGHT, EditorPalette, set_palette_for
from mathix.editor.typography import (
    DEFAULT_TITLE_SCALES,
    TITLE_SCALE_LIMITS,
    set_title_scales,
)
from mathix.platform.atomic_write import atomic_write_text
from mathix.platform.paths import config_dir
from mathix.ui.themes.active import set_interface_family, set_serif_preference
from mathix.ui.themes.fonts import SERIF_PREFERENCE
from mathix.ui.themes.tokens import (
    GRUVBOX_DARK_TOKENS,
    GRUVBOX_LIGHT_TOKENS,
    Tokens,
    set_tokens_for,
)

APPEARANCE_FILE_NAME = "appearance.toml"
DEFAULT_INTERFACE_FONT = "Helvetica"
SIZE_LIMITS = (0, 32)  # radius, in pixels
_SECTIONS = ("interface", "editor")
_TITLE_KEYS = ("h1_scale", "h2_scale")
_TOP_LEVEL = ("dark", "light", "fonts", "titles")

_HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_RGBA = re.compile(
    r"^rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*(?:,\s*(?:0|1|0?\.\d+|1\.0+)\s*)?\)$"
)
# Only these may be written as rgba(...): the style sheet accepts it, a Qt palette does not.
_RGBA_FIELDS = frozenset({"accent_soft", "select_bg"})

TOKEN_HELP = {
    "chrome": "status bar, sidebar and side panels: the frame around the page",
    "panel": "text boxes, cards and menus",
    "canvas": "the writing surface and dialogs",
    "raised": "buttons and hovered rows",
    "raised_hover": "pressed or strongly hovered buttons",
    "border": "thin lines between areas",
    "text": "normal text",
    "text_strong": "titles and selected rows",
    "text_muted": "secondary labels and the status bar",
    "accent": "focus ring, checked buttons, the main button",
    "accent_soft": "translucent accent behind selected rows (rgba(r, g, b, alpha) allowed)",
    "on_accent": "text drawn on top of the accent color",
    "title": "library name, panel titles and Settings page titles (serif font)",
    "folder": "folder names in the file tree and Settings categories",
    "select_bg": "the selected row of a list or tree (rgba(...) allowed)",
    "select_fg": "text on the selected row",
    "success": "saved and success marks",
    "danger": "errors and delete actions",
    "radius": "corner roundness of cards and dialogs, in pixels",
    "radius_small": "corner roundness of buttons and inputs, in pixels",
}
PALETTE_HELP = {
    "background": "the page of the editor",
    "text": "normal text",
    "selection": "selected text",
    "grid": "the grid lines (when the grid is on)",
    "rule": "the horizontal lines of the ruled paper (grid off)",
    "margin": "the vertical margin line on the left",
    "gutter": "the line-number column",
    "line_numbers": "the line numbers",
    "heading": "# titles",
    "bold": "**bold** text",
    "italic": "*italic* text",
    "marker": "the ** * ~~ marks around styled text, code fences and table dividers",
    "list_marker": "list dashes, quote marks, task boxes, table bars and rules",
    "quote": "> quoted text",
    "link": "[[links to notes]] and ticked task boxes",
    "external_link": "[web links](https://...)",
    "image": "![images](picture.png)",
    "math": "$formulas$",
    "math_bg": "background behind formulas",
    "code": "`code`",
    "code_bg": "background behind code and quotes",
}


# The colors the Settings window lets you change, grouped by role. The others (and the whole
# editor palette) stay in the appearance file for people who want finer control.
TOKEN_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("primary", ("canvas", "chrome", "panel", "text")),
    ("secondary", ("raised", "border", "text_muted", "title", "folder")),
    ("accent", ("accent", "on_accent", "select_bg", "select_fg", "success", "danger")),
)


@dataclass(frozen=True, slots=True)
class Appearance:
    """Everything the appearance file controls, already checked."""

    dark_tokens: Tokens = GRUVBOX_DARK_TOKENS
    light_tokens: Tokens = GRUVBOX_LIGHT_TOKENS
    dark_palette: EditorPalette = GRUVBOX_DARK
    light_palette: EditorPalette = GRUVBOX_LIGHT
    interface_font: str = DEFAULT_INTERFACE_FONT
    serif_fonts: tuple[str, ...] = SERIF_PREFERENCE
    title_h1: float = DEFAULT_TITLE_SCALES["h1"]
    title_h2: float = DEFAULT_TITLE_SCALES["h2"]
    warnings: tuple[str, ...] = ()


def appearance_path() -> Path:
    """Where the appearance file lives."""
    return config_dir() / APPEARANCE_FILE_NAME


def _is_color(name: str, value: object, *, allow_rgba: bool) -> bool:
    if not isinstance(value, str):
        return False
    return bool(_HEX.match(value) or (allow_rgba and name in _RGBA_FIELDS and _RGBA.match(value)))


def _checked_values(
    section: str, data: object, defaults: Any, warnings: list[str]
) -> dict[str, Any]:
    """The valid entries of one table, as ``{field: value}``; others add a warning."""
    if data is None:
        return {}
    if not isinstance(data, Mapping):
        warnings.append(f"[{section}] must be a table")
        return {}
    known = {field.name: getattr(defaults, field.name) for field in fields(defaults)}
    good: dict[str, Any] = {}
    for key, value in data.items():
        if key not in known:
            warnings.append(f"[{section}] {key}: unknown name")
        elif isinstance(known[key], int):
            low, high = SIZE_LIMITS
            if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high:
                good[key] = value
            else:
                warnings.append(f"[{section}] {key}: use a whole number from {low} to {high}")
        elif _is_color(key, value, allow_rgba=isinstance(defaults, Tokens)):
            good[key] = value
        else:
            warnings.append(f"[{section}] {key}: {value!r} is not a color like #rrggbb")
    return good


def _checked_float(section: str, key: str, value: object, default: float, warnings: list[str]):  # type: ignore[no-untyped-def]
    low, high = TITLE_SCALE_LIMITS
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high
    if not ok:
        warnings.append(f"[{section}] {key}: use a number from {low} to {high}")
        return default
    return float(value)  # type: ignore[arg-type]


def _checked_font_list(
    value: object, default: tuple[str, ...], warnings: list[str]
) -> tuple[str, ...]:
    if isinstance(value, str):
        value = [value]
    if isinstance(value, list) and value and all(isinstance(v, str) and v.strip() for v in value):
        return tuple(v.strip() for v in value)
    warnings.append('[fonts] serif: use a list of font names, like ["Georgia", "serif"]')
    return default


def _themes_from(data: Mapping[str, Any], warnings: list[str]) -> dict[str, Any]:
    """The tokens and editor palette of both themes."""
    result: dict[str, Any] = {}
    for theme, base_tokens, base_palette in (
        ("dark", GRUVBOX_DARK_TOKENS, GRUVBOX_DARK),
        ("light", GRUVBOX_LIGHT_TOKENS, GRUVBOX_LIGHT),
    ):
        section = data.get(theme)
        if section is not None and not isinstance(section, Mapping):
            warnings.append(f"[{theme}] must be a table")
            section = {}
        section = section or {}
        warnings.extend(f"[{theme}.{n}]: unknown section" for n in section if n not in _SECTIONS)
        ui = _checked_values(f"{theme}.interface", section.get("interface"), base_tokens, warnings)
        ed = _checked_values(f"{theme}.editor", section.get("editor"), base_palette, warnings)
        result[f"{theme}_tokens"] = replace(base_tokens, **ui)
        result[f"{theme}_palette"] = replace(base_palette, **ed)
    return result


def _fonts_from(table: object, warnings: list[str]) -> dict[str, Any]:
    if not isinstance(table, Mapping):
        warnings.append("[fonts] must be a table")
        return {}
    result: dict[str, Any] = {}
    interface = table.get("interface", DEFAULT_INTERFACE_FONT)
    if isinstance(interface, str) and interface.strip():
        result["interface_font"] = interface.strip()
    else:
        warnings.append("[fonts] interface: use a font name")
    if "serif" in table:
        result["serif_fonts"] = _checked_font_list(table["serif"], SERIF_PREFERENCE, warnings)
    warnings.extend(f"[fonts] {k}: unknown name" for k in table if k not in ("interface", "serif"))
    return result


def _titles_from(table: object, warnings: list[str]) -> dict[str, Any]:
    if not isinstance(table, Mapping):
        warnings.append("[titles] must be a table")
        return {}
    result: dict[str, Any] = {}
    for key, field_name in (("h1_scale", "title_h1"), ("h2_scale", "title_h2")):
        if key in table:
            default = DEFAULT_TITLE_SCALES[key[:2]]
            result[field_name] = _checked_float("titles", key, table[key], default, warnings)
    warnings.extend(f"[titles] {k}: unknown name" for k in table if k not in _TITLE_KEYS)
    return result


def appearance_from_dict(data: Mapping[str, Any]) -> Appearance:
    """Build a valid ``Appearance`` from the parsed file; wrong entries keep their default."""
    warnings: list[str] = []
    result = _themes_from(data, warnings)
    result.update(_fonts_from(data.get("fonts") or {}, warnings))
    result.update(_titles_from(data.get("titles") or {}, warnings))
    warnings.extend(f"[{k}]: unknown section" for k in data if k not in _TOP_LEVEL)
    return Appearance(**result, warnings=tuple(warnings))


def load_appearance(path: Path | None = None) -> Appearance:
    """Read the appearance file. A missing file means the defaults; a broken one too."""
    path = path or appearance_path()
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return Appearance()
    except (OSError, UnicodeDecodeError) as exc:
        return Appearance(warnings=(f"{path.name}: could not be read ({exc})",))
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return Appearance(warnings=(f"{path.name}: {exc}",))
    return appearance_from_dict(data)


def apply_appearance(appearance: Appearance) -> None:
    """Make ``appearance`` the look the rest of the program reads (no windows are touched)."""
    set_tokens_for("dark", appearance.dark_tokens)
    set_tokens_for("light", appearance.light_tokens)
    set_palette_for("dark", appearance.dark_palette)
    set_palette_for("light", appearance.light_palette)
    set_title_scales(appearance.title_h1, appearance.title_h2)
    set_interface_family(appearance.interface_font)
    set_serif_preference(appearance.serif_fonts)


def _toml_value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _table(header: str, defaults: Any, help_text: Mapping[str, str]) -> list[str]:
    lines = [f"[{header}]"]
    for field in fields(defaults):
        lines.append(f"# {help_text[field.name]}")
        lines.append(f"{field.name} = {_toml_value(getattr(defaults, field.name))}")
    lines.append("")
    return lines


def default_appearance_text() -> str:
    """The appearance file with every default value and a comment on each one."""
    serif = ", ".join(_toml_value(name) for name in SERIF_PREFERENCE)
    lines = [
        "# Mathix appearance. Change a value, save the file, and Mathix updates by itself.",
        "# Delete a line to go back to its default. A wrong value is ignored with a warning.",
        '# Colors are "#rrggbb" (a few also accept rgba(r, g, b, alpha)).',
        "",
        "[fonts]",
        "# font of buttons, menus, lists and the editor text",
        f"interface = {_toml_value(DEFAULT_INTERFACE_FONT)}",
        "# fonts for titles, best first; the first one installed is used",
        f"serif = [{serif}]",
        "",
        "[titles]",
        "# size of # and ## titles, in times the normal text size",
        f"h1_scale = {DEFAULT_TITLE_SCALES['h1']}",
        f"h2_scale = {DEFAULT_TITLE_SCALES['h2']}",
        "",
    ]
    for theme, tokens, palette in (
        ("dark", GRUVBOX_DARK_TOKENS, GRUVBOX_DARK),
        ("light", GRUVBOX_LIGHT_TOKENS, GRUVBOX_LIGHT),
    ):
        lines.append(f"# ---- {theme} theme: the interface ----")
        lines += _table(f"{theme}.interface", tokens, TOKEN_HELP)
        lines.append(f"# ---- {theme} theme: the editor ----")
        lines += _table(f"{theme}.editor", palette, PALETTE_HELP)
    return "\n".join(lines)


def update_appearance_text(text: str, edits: Mapping[str, Mapping[str, str]]) -> str:
    """The appearance file ``text`` with some values changed, everything else left as it is.

    ``edits`` maps a table name (``"dark.interface"``) to ``{name: value}``. A value that is
    already in the file is replaced in place; a missing one is added under its table; a
    missing table is added at the end. Comments and the other lines are not touched.
    """
    lines = text.splitlines()
    for table, values in edits.items():
        header = re.compile(rf"^\s*\[{re.escape(table)}\]\s*(#.*)?$")
        start = next((i for i, line in enumerate(lines) if header.match(line)), None)
        if start is None:
            if lines and lines[-1].strip():
                lines.append("")
            lines.append(f"[{table}]")
            lines.extend(f"{name} = {_toml_value(value)}" for name, value in values.items())
            continue
        for name, value in values.items():
            end = next(
                (i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("[")),
                len(lines),
            )
            key = re.compile(rf"^\s*{re.escape(name)}\s*=")
            found = next((i for i in range(start + 1, end) if key.match(lines[i])), None)
            new_line = f"{name} = {_toml_value(value)}"
            if found is None:
                lines.insert(start + 1, new_line)
            else:
                lines[found] = new_line
    return "\n".join(lines) + "\n"


def ensure_appearance_file(path: Path | None = None) -> Path:
    """Create the appearance file with the defaults if it is not there yet; return its path."""
    path = path or appearance_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(path, default_appearance_text())
    return path
