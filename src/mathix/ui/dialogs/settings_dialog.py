# SPDX-License-Identifier: GPL-3.0-only
"""The Settings window: categories on the left, options on the right.

Options are grouped by purpose (General, Appearance, Editor, Behavior, Backup), every option
has a tooltip, a search box filters them, and each page has a "Restore defaults" button.
Appearance changes (theme, colors, fonts, justify...) are shown on the real window while the
user chooses; Cancel puts everything back, OK keeps it.
"""

from __future__ import annotations

import tomllib
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, Protocol

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from mathix.i18n import tr
from mathix.platform.atomic_write import atomic_write_text
from mathix.platform.backup import default_backup_root
from mathix.platform.settings import (
    STARTUP_FOLDER,
    Settings,
    clean_attachment_folder,
)
from mathix.ui.dialogs.settings_pages import SettingsPages, _Entry
from mathix.ui.themes.active import active_theme_name
from mathix.ui.themes.appearance import (
    Appearance,
    appearance_from_dict,
    appearance_path,
    ensure_appearance_file,
    load_appearance,
    update_appearance_text,
)
from mathix.ui.themes.presets import (
    DEFAULT_PRESET,
    apply_preset,
    backup_path,
    current_preset_id,
    preset_by_id,
    preset_text,
)
from mathix.ui.themes.resolve import DARK, LIGHT
from mathix.ui.widgets.buttons import Button
from mathix.ui.widgets.motion import FadeStackedWidget, fade_window_in


class SettingsPreview(Protocol):
    """What the window being edited offers so changes can be seen before OK."""

    def preview_settings(self, settings: Settings) -> None:
        """Show the look-related values of ``settings`` on screen (nothing is saved)."""

    def preview_appearance(self, appearance: Appearance | None) -> None:
        """Show ``appearance`` on screen; ``None`` goes back to the saved file."""


# Which settings each page owns: the page's "Restore defaults" button resets exactly these.
_PAGE_FIELDS: dict[str, tuple[str, ...]] = {
    "general": ("startup_mode", "startup_folder", "language"),
    "appearance": (
        "theme",
        "ui_font_size",
        "animations",
        "sidebar_compact",
        "sidebar_hide_delay_ms",
    ),
    "editor": (
        "editor_font_family",
        "editor_font_size",
        "justify_text",
        "show_grid",
        "show_line_numbers",
    ),
    "behavior": (
        "autosave_interval_ms",
        "auto_align_tables",
        "relink_images_on_move",
        "show_formula_popup",
        "click_to_edit",
        "attachment_folder",
    ),
    "backup": (
        "backup_enabled",
        "backup_interval_minutes",
        "backup_keep",
        "backup_directory",
    ),
}
# Settings that change how the real window looks, so they are previewed while choosing.
PREVIEW_FIELDS = (
    "theme",
    "ui_font_size",
    "animations",
    "sidebar_compact",
    "editor_font_family",
    "editor_font_size",
    "justify_text",
    "show_grid",
    "show_line_numbers",
)


class SettingsDialog(SettingsPages):
    """Edit a ``Settings`` value. Read the result with ``result_settings()``."""

    def __init__(
        self,
        settings: Settings,
        parent: QWidget | None = None,
        *,
        preview: SettingsPreview | None = None,
        initial_page: str = "general",
    ) -> None:
        """Build all pages and fill them with ``settings``."""
        super().__init__(parent)
        self._original = settings  # values with no control here (sidebar width) are kept
        self._preview = preview
        self._loading = True  # controls are being filled: they must not trigger a preview
        self._entries: list[_Entry] = []
        self._forms: list[QFormLayout | None] = []
        self._section_labels: list[tuple[QLabel, int]] = []
        self._current_page = 0
        self._current_section: QLabel | None = None
        # The color scheme: the one in the appearance file now, and the user's tweaks to it.
        self._file_appearance = load_appearance()
        self._loaded_scheme = current_preset_id()
        self._scheme_cache: dict[str, Appearance] = {}
        self._overrides: dict[str, dict[str, str]] = {DARK: {}, LIGHT: {}}

        self.setWindowTitle(tr("settings.title"))
        self.resize(820, 580)
        self.setMinimumSize(680, 440)

        self._search = QLineEdit()
        self._search.setPlaceholderText(tr("settings.search"))
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self._filter)
        self._no_match = QLabel(tr("settings.search_none"))
        self._no_match.setObjectName("settingsHint")
        self._no_match.setWordWrap(True)
        self._no_match.hide()
        self._categories = QListWidget()
        self._pages = FadeStackedWidget()
        self._page_ids: list[str] = []
        for page_id, title, build in (
            ("general", tr("settings.cat_general"), self._build_general_page),
            ("appearance", tr("settings.cat_appearance"), self._build_appearance_page),
            ("editor", tr("settings.cat_editor"), self._build_editor_page),
            ("behavior", tr("settings.cat_behavior"), self._build_behavior_page),
            ("backup", tr("settings.cat_backup"), self._build_backup_page),
            ("markdown", tr("settings.cat_markdown"), self._build_markdown_page),
        ):
            self._add_page(page_id, title, build)
        self._categories.currentRowChanged.connect(self._pages.setCurrentIndex)
        self._categories.setCurrentRow(max(0, self._page_ids.index(initial_page)))

        self._lay_out()
        self.set_values(settings)
        self._connect_previews()

    def _lay_out(self) -> None:
        """Place the search box, categories, pages and buttons in the window."""
        buttons = QDialogButtonBox()
        ok_button = Button(tr("common.ok"), variant="primary")
        ok_button.setDefault(True)
        cancel_button = Button(tr("common.cancel"))
        restore_button = Button(tr("settings.restore_all"), variant="ghost")
        buttons.addButton(ok_button, QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(cancel_button, QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton(restore_button, QDialogButtonBox.ButtonRole.ResetRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        restore_button.clicked.connect(self.restore_defaults)

        # Left column (search and categories) touches the window edge; the page and the
        # buttons sit inside a padded area on the right.
        left = QVBoxLayout()
        left.setContentsMargins(10, 12, 0, 12)
        left.setSpacing(8)
        left.addWidget(self._search)
        left.addWidget(self._categories, stretch=1)
        left.addWidget(self._no_match)
        left_holder = QWidget()
        left_holder.setFixedWidth(190)
        left_holder.setLayout(left)
        right = QVBoxLayout()
        right.setContentsMargins(24, 20, 24, 16)
        right.setSpacing(16)
        right.addWidget(self._pages, stretch=1)
        right.addWidget(buttons)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(left_holder)
        layout.addLayout(right, stretch=1)

    # -----------------------------------------------------------------------
    # Building pages
    # -----------------------------------------------------------------------

    def _add_page(self, page_id: str, title: str, build: Callable[[], QWidget]) -> None:
        """Build one page, put it under its title (with a reset button) and list it."""
        index = len(self._page_ids)
        self._page_ids.append(page_id)
        self._current_page = index
        self._current_section = None
        page = build()
        is_form = page_id != "markdown"
        self._forms.append(page.layout() if is_form else None)  # type: ignore[arg-type]

        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        header = QHBoxLayout()
        label = QLabel(title)
        label.setObjectName("settingsPageTitle")
        header.addWidget(label, stretch=1)
        if is_form:
            reset = Button(tr("settings.reset_page"), variant="ghost")
            reset.setToolTip(tr("settings.reset_page_tip"))
            reset.clicked.connect(lambda _checked=False, i=index: self._reset_page(i))
            header.addWidget(reset)
        layout.addLayout(header)
        if is_form:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setWidget(page)
            layout.addWidget(scroll, stretch=1)
        else:
            layout.addWidget(page, stretch=1)
        self._categories.addItem(title)
        self._pages.addWidget(holder)

    def _open_backup_folder(self) -> None:
        folder = Path(self._backup_directory.text().strip() or default_backup_root())
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _open_appearance_file(self) -> None:
        """Open the appearance file in the user's text editor (created with defaults first)."""
        try:
            path = ensure_appearance_file()
        except OSError as exc:
            QMessageBox.warning(
                self, tr("common.error"), tr("settings.appearance_file_error", error=exc)
            )
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    # -----------------------------------------------------------------------
    # Search
    # -----------------------------------------------------------------------

    def _filter(self, text: str) -> None:
        """Show only the options that match ``text`` (all of them when it is empty)."""
        needle = text.strip().casefold()
        matches = [0] * len(self._page_ids)
        shown_sections: set[int] = set()
        for entry in self._entries:
            visible = not needle or needle in entry.text
            form = self._forms[entry.page]
            if form is not None:
                for widget in entry.widgets:
                    form.setRowVisible(widget, visible)
            if visible:
                matches[entry.page] += 1
                if entry.section is not None:
                    shown_sections.add(id(entry.section))
        for label, page in self._section_labels:
            form = self._forms[page]
            if form is not None:
                form.setRowVisible(label, not needle or id(label) in shown_sections)
        for index, page_id in enumerate(self._page_ids):
            if page_id == "markdown":  # a reference, not options: kept only without a search
                matches[index] = 0 if needle else 1
            self._categories.item(index).setHidden(matches[index] == 0)
        first = next((i for i, count in enumerate(matches) if count), None)
        self._no_match.setVisible(first is None)
        if first is not None and matches[self._categories.currentRow()] == 0:
            self._categories.setCurrentRow(first)

    # -----------------------------------------------------------------------
    # Color scheme and live preview
    # -----------------------------------------------------------------------

    def _connect_previews(self) -> None:
        """Every look-related control repaints the real window when it changes."""
        for combo in (self._theme, self._font_family):
            combo.currentIndexChanged.connect(self._on_visual_changed)
        self._animations.toggled.connect(self._on_visual_changed)
        for box in (self._ui_font_size, self._font_size):
            box.valueChanged.connect(self._on_visual_changed)
        for check in (
            self._sidebar_compact,
            self._justify_text,
            self._show_grid,
            self._show_line_numbers,
        ):
            check.toggled.connect(self._on_visual_changed)
        self._loading = False
        self._refresh_colors()

    def _on_visual_changed(self, *_args: object) -> None:
        if self._loading:
            return
        if self._preview is not None:
            self._preview.preview_settings(self.result_settings())
        self._refresh_colors()  # the theme may have changed

    def _scheme_appearance(self) -> Appearance:
        """The colors of the chosen scheme, before the user's single-color tweaks."""
        scheme = self._preset.currentData()
        if scheme is None:
            return self._file_appearance
        if scheme not in self._scheme_cache:
            self._scheme_cache[scheme] = appearance_from_dict(tomllib.loads(preset_text(scheme)))
        return self._scheme_cache[scheme]

    def _effective_appearance(self) -> Appearance:
        """The chosen scheme with the user's color tweaks on top."""
        base = self._scheme_appearance()
        dark: dict[str, Any] = dict(self._overrides[DARK])
        light: dict[str, Any] = dict(self._overrides[LIGHT])
        return replace(
            base,
            dark_tokens=replace(base.dark_tokens, **dark),
            light_tokens=replace(base.light_tokens, **light),
        )

    def _shown_theme(self) -> str:
        """The theme whose colors the color list edits: the one the window is showing."""
        setting = self._theme.currentData()
        return setting if setting in (DARK, LIGHT) else active_theme_name()

    def _refresh_colors(self) -> None:
        theme = self._shown_theme()
        base = getattr(self._scheme_appearance(), f"{theme}_tokens")
        current = replace(base, **self._overrides[theme])
        label = tr("settings.theme_dark") if theme == DARK else tr("settings.theme_light")
        self._colors.show_colors(label, current, base)

    def _repaint_scheme(self) -> None:
        if self._preview is not None:
            self._preview.preview_appearance(self._effective_appearance())
        self._refresh_colors()

    def _on_scheme_changed(self, *_args: object) -> None:
        if self._loading:
            return
        self._overrides = {DARK: {}, LIGHT: {}}  # a new scheme starts without tweaks
        self._repaint_scheme()

    def _on_color_edited(self, name: str, value: str) -> None:
        theme = self._shown_theme()
        base = getattr(self._scheme_appearance(), f"{theme}_tokens")
        if value == str(getattr(base, name)):
            self._overrides[theme].pop(name, None)
        else:
            self._overrides[theme][name] = value
        self._repaint_scheme()

    def _reset_color_tweaks(self) -> None:
        """Drop every single-color change and go back to the chosen scheme."""
        self._overrides = {DARK: {}, LIGHT: {}}
        self._repaint_scheme()

    def _select_scheme(self, scheme: str) -> None:
        self._overrides = {DARK: {}, LIGHT: {}}
        index = self._preset.findData(scheme)
        if index >= 0 and index != self._preset.currentIndex():
            self._preset.setCurrentIndex(index)  # reports the change by itself
        else:
            self._repaint_scheme()

    def _save_appearance(self) -> bool:
        """Write the chosen scheme and color tweaks into the appearance file.

        Returns ``False`` when the user answered "No" to replacing their own file, which keeps
        the window open.
        """
        scheme = self._preset.currentData()
        edits = {
            f"{theme}.interface": values for theme, values in self._overrides.items() if values
        }
        new_scheme = scheme is not None and scheme != self._loaded_scheme
        if not new_scheme and not edits:
            return True
        path = appearance_path()
        try:
            if new_scheme:
                if path.exists() and current_preset_id(path) is None:  # their edits would go
                    answer = QMessageBox.question(
                        self,
                        tr("settings.preset"),
                        tr(
                            "settings.preset_confirm",
                            name=preset_by_id(scheme).name,
                            backup=backup_path(path).name,
                        ),
                    )
                    if answer != QMessageBox.StandardButton.Yes:
                        return False
                apply_preset(scheme, path)
            if edits:
                ensure_appearance_file(path)
                text = path.read_text(encoding="utf-8")
                atomic_write_text(path, update_appearance_text(text, edits))
        except OSError as exc:
            QMessageBox.warning(self, tr("common.error"), tr("settings.preset_error", error=exc))
        return True

    # -----------------------------------------------------------------------
    # Values in and out
    # -----------------------------------------------------------------------

    def _update_enabled_states(self, *_args: object) -> None:
        self._startup_folder_row.setEnabled(self._startup_mode.currentData() == STARTUP_FOLDER)
        self._sidebar_delay.setEnabled(self._sidebar_compact.isChecked())
        backup_on = self._backup_enabled.isChecked()
        for widget in (self._backup_interval, self._backup_keep, self._backup_directory):
            widget.setEnabled(backup_on)

    @staticmethod
    def _select(combo: QComboBox, value: str) -> None:
        """Pick the entry whose data is ``value`` (the first entry if there is none)."""
        combo.setCurrentIndex(max(0, combo.findData(value)))

    def set_values(self, settings: Settings) -> None:
        """Fill every control from ``settings``."""
        was_loading = self._loading
        self._loading = True
        self._select(self._startup_mode, settings.startup_mode)
        self._startup_folder.setText(settings.startup_folder)
        self._select(self._language, settings.language)
        self._select(self._theme, settings.theme)
        self._select(self._font_family, settings.editor_font_family)
        self._font_size.setValue(settings.editor_font_size)
        self._autosave_ms.setValue(settings.autosave_interval_ms)
        self._show_grid.setChecked(settings.show_grid)
        self._justify_text.setChecked(settings.justify_text)
        self._auto_align_tables.setChecked(settings.auto_align_tables)
        self._relink_images.setChecked(settings.relink_images_on_move)
        self._show_line_numbers.setChecked(settings.show_line_numbers)
        self._show_formula_popup.setChecked(settings.show_formula_popup)
        self._click_to_edit.setChecked(settings.click_to_edit)
        self._click_to_edit.setChecked(settings.click_to_edit)
        self._attachment_folder.setText(settings.attachment_folder)
        self._ui_font_size.setValue(settings.ui_font_size)
        self._animations.setChecked(settings.animations)
        self._sidebar_compact.setChecked(settings.sidebar_compact)
        self._sidebar_delay.setValue(settings.sidebar_hide_delay_ms)
        self._backup_enabled.setChecked(settings.backup_enabled)
        self._backup_interval.setValue(settings.backup_interval_minutes)
        self._backup_keep.setValue(settings.backup_keep)
        self._backup_directory.setText(settings.backup_directory)
        self._update_enabled_states()
        self._loading = was_loading
        if not was_loading:
            self._on_visual_changed()

    def _reset_page(self, index: int) -> None:
        """Put the options of one page back to their defaults (the colors too, on Appearance)."""
        page_id = self._page_ids[index]
        defaults = Settings()
        changes = {name: getattr(defaults, name) for name in _PAGE_FIELDS.get(page_id, ())}
        self.set_values(replace(self.result_settings(), **changes))
        if page_id == "appearance":
            self._select_scheme(DEFAULT_PRESET)

    def restore_defaults(self) -> None:
        """Every option, and the color scheme, back to the defaults (shown, not yet saved)."""
        self.set_values(Settings())
        self._select_scheme(DEFAULT_PRESET)

    def showEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        super().showEvent(event)
        fade_window_in(self)

    def reject(self) -> None:
        """Cancel: put the window back as it was before any preview."""
        if self._preview is not None:
            self._preview.preview_settings(self._original)
            self._preview.preview_appearance(None)
        super().reject()

    def accept(self) -> None:
        """Close the window, unless the images folder name cannot be used (then say why)."""
        typed = self._attachment_folder.text().strip()
        if typed and clean_attachment_folder(typed) != typed.replace("\\", "/").rstrip("/"):
            QMessageBox.warning(
                self,
                tr("settings.attachment_folder"),
                tr("settings.attachment_folder_invalid", folder=typed),
            )
            return
        if not self._save_appearance():
            return
        if self._preview is not None:
            self._preview.preview_appearance(None)  # show what the file really holds now
        super().accept()

    def result_settings(self) -> Settings:
        """The settings the controls currently show."""
        return replace(
            self._original,
            startup_mode=self._startup_mode.currentData(),
            startup_folder=self._startup_folder.text().strip(),
            language=self._language.currentData(),
            theme=self._theme.currentData(),
            editor_font_family=self._font_family.currentData() or "",
            editor_font_size=self._font_size.value(),
            autosave_interval_ms=self._autosave_ms.value(),
            show_grid=self._show_grid.isChecked(),
            justify_text=self._justify_text.isChecked(),
            auto_align_tables=self._auto_align_tables.isChecked(),
            relink_images_on_move=self._relink_images.isChecked(),
            show_line_numbers=self._show_line_numbers.isChecked(),
            show_formula_popup=self._show_formula_popup.isChecked(),
            click_to_edit=self._click_to_edit.isChecked(),
            attachment_folder=clean_attachment_folder(self._attachment_folder.text()),
            ui_font_size=self._ui_font_size.value(),
            animations=self._animations.isChecked(),
            sidebar_compact=self._sidebar_compact.isChecked(),
            sidebar_hide_delay_ms=self._sidebar_delay.value(),
            backup_enabled=self._backup_enabled.isChecked(),
            backup_interval_minutes=self._backup_interval.value(),
            backup_keep=self._backup_keep.value(),
            backup_directory=self._backup_directory.text().strip(),
        )
