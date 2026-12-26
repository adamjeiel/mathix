# SPDX-License-Identifier: GPL-3.0-only
"""The pages of the Settings window and the helpers that lay out their options.

``SettingsDialog`` inherits from ``SettingsPages``, which only creates the controls.
Reading, previewing and saving the values stay in ``settings_dialog.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from mathix.i18n import LANGUAGE_NAMES, LANGUAGES, SYSTEM_LANGUAGE, tr
from mathix.platform.backup import default_backup_root
from mathix.platform.settings import (
    DEFAULT_ATTACHMENT_FOLDER,
    LIMITS,
    STARTUP_FOLDER,
    STARTUP_LAST,
)
from mathix.ui.dialogs.settings_colors import ColorEditor
from mathix.ui.themes.appearance import (
    appearance_path,
)
from mathix.ui.themes.presets import (
    PRESETS,
)
from mathix.ui.themes.resolve import THEME_CHOICES
from mathix.ui.widgets.buttons import Button
from mathix.ui.widgets.cheatsheet_html import cheatsheet_html


@dataclass(frozen=True)
class _Entry:
    """One option as the search sees it: where it lives and what text describes it."""

    page: int
    widgets: tuple[QWidget, ...]  # every widget of its rows (the control, its hint)
    text: str  # lower-case label, tooltip and hint
    section: QLabel | None


def _page_form(page: QWidget) -> QFormLayout:
    """The form of one settings page, with roomy, consistent spacing."""
    form = QFormLayout(page)
    form.setContentsMargins(0, 0, 8, 0)
    form.setHorizontalSpacing(20)
    form.setVerticalSpacing(12)
    form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    return form


def _spin(name: str, *, step: int = 1, suffix: str = "") -> QSpinBox:
    """A number box limited to the range allowed for the setting ``name``."""
    box = QSpinBox()
    box.setRange(*LIMITS[name])
    box.setSingleStep(step)
    box.setSuffix(suffix)
    return box


class SettingsPages(QDialog):
    """Builds the controls of each Settings page."""

    _entries: list[_Entry]
    _section_labels: list[tuple[QLabel, int]]
    _current_page: int
    _current_section: QLabel | None
    _loaded_scheme: str | None

    if TYPE_CHECKING:  # provided by SettingsDialog

        def _update_enabled_states(self, *_args: object) -> None: ...
        def _on_scheme_changed(self, *_args: object) -> None: ...
        def _open_backup_folder(self) -> None: ...
        def _open_appearance_file(self) -> None: ...
        def _reset_color_tweaks(self) -> None: ...
        def _on_color_edited(self, name: str, value: str) -> None: ...

    def _section(self, form: QFormLayout, title_key: str) -> None:
        """Start a titled group of options on the current page."""
        label = QLabel(tr(title_key))
        label.setObjectName("settingsGroup")
        form.addRow(label)
        self._current_section = label
        self._section_labels.append((label, self._current_page))

    def _row(
        self,
        form: QFormLayout,
        label: str | None,
        field: QWidget,
        tip: str,
        hint: str | None = None,
    ) -> None:
        """Add an option: its label (none for a check box), control, tooltip and hint."""
        field.setToolTip(tip)
        texts = [tip]
        if label is None:
            form.addRow(field)
            if isinstance(field, QCheckBox):
                texts.append(field.text())
        else:
            caption = QLabel(label)
            caption.setToolTip(tip)
            form.addRow(caption, field)
            texts.append(label)
        widgets = [field]
        if hint:
            hint_label = QLabel(hint)
            hint_label.setObjectName("settingsHint")
            hint_label.setWordWrap(True)
            form.addRow(hint_label)
            widgets.append(hint_label)
            texts.append(hint)
        self._entries.append(
            _Entry(
                self._current_page, tuple(widgets), " ".join(texts).casefold(), self._section_of()
            )
        )

    def _section_of(self) -> QLabel | None:
        return self._current_section

    def _folder_row(self, line: QLineEdit, *extra: Button) -> QWidget:
        """A text box with a "Browse..." button (and optional extra buttons)."""
        browse = Button(tr("settings.browse"))
        browse.clicked.connect(lambda: self._browse_folder(line))
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(line, stretch=1)
        layout.addWidget(browse)
        for button in extra:
            layout.addWidget(button)
        return row

    def _browse_folder(self, line: QLineEdit) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, tr("settings.choose_folder"), line.text() or str(Path.home())
        )
        if folder:
            line.setText(folder)

    def _build_markdown_page(self) -> QWidget:
        """A read-only reference of the Markdown syntax (nothing here is a setting)."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        reference = QTextBrowser()
        reference.setOpenLinks(False)
        reference.setHtml(cheatsheet_html())
        layout.addWidget(reference)
        return page

    def _build_general_page(self) -> QWidget:
        """Options for start-up and language."""
        page = QWidget()
        form = _page_form(page)
        self._startup_mode = QComboBox()
        self._startup_mode.addItem(tr("settings.startup_last"), STARTUP_LAST)
        self._startup_mode.addItem(tr("settings.startup_folder"), STARTUP_FOLDER)
        self._language = QComboBox()
        self._language.addItem(tr("settings.language_system"), SYSTEM_LANGUAGE)
        for code in LANGUAGES:
            self._language.addItem(LANGUAGE_NAMES[code], code)
        self._startup_folder = QLineEdit()
        self._startup_folder_row = self._folder_row(self._startup_folder)
        self._startup_mode.currentIndexChanged.connect(self._update_enabled_states)
        self._section(form, "settings.sec_language")
        self._row(
            form,
            tr("settings.language"),
            self._language,
            tr("settings.tip_language"),
            tr("settings.language_note"),
        )
        self._section(form, "settings.sec_startup")
        self._row(
            form, tr("settings.when_starts"), self._startup_mode, tr("settings.tip_startup_mode")
        )
        self._row(
            form,
            tr("settings.library_folder"),
            self._startup_folder_row,
            tr("settings.tip_library_folder"),
        )
        return page

    def _build_appearance_page(self) -> QWidget:
        """Options for theme, colors, interface size and sidebar."""
        page = QWidget()
        form = _page_form(page)
        self._theme = QComboBox()
        theme_names = {
            "system": tr("settings.theme_system"),
            "dark": tr("settings.theme_dark"),
            "light": tr("settings.theme_light"),
        }
        for value in THEME_CHOICES:
            self._theme.addItem(theme_names[value], value)
        self._ui_font_size = _spin("ui_font_size", suffix=" pt")
        self._animations = QCheckBox(tr("settings.animations"))
        self._sidebar_compact = QCheckBox(tr("settings.sidebar_compact"))
        self._sidebar_delay = _spin("sidebar_hide_delay_ms", step=100, suffix=" ms")
        self._sidebar_compact.toggled.connect(self._update_enabled_states)

        self._section(form, "settings.sec_theme")
        self._row(form, tr("settings.theme"), self._theme, tr("settings.tip_theme"))

        self._section(form, "settings.sec_colors")
        self._row(
            form,
            tr("settings.preset"),
            self._build_preset_combo(),
            tr("settings.tip_preset"),
            tr("settings.colors_intro"),
        )
        self._colors = ColorEditor()
        self._colors.color_edited.connect(self._on_color_edited)
        self._colors.reset_all_requested.connect(self._reset_color_tweaks)
        form.addRow(self._colors)
        color_words = " ".join(
            tr(key) for key in ("settings.sec_colors", "settings.color_group_primary")
        )
        self._entries.append(
            _Entry(
                self._current_page,
                (self._colors,),
                f"{color_words} {tr('settings.color_group_secondary')} "
                f"{tr('settings.color_group_accent')}".casefold(),
                self._current_section,
            )
        )
        open_file = Button(tr("settings.appearance_open_file"))
        open_file.clicked.connect(self._open_appearance_file)
        self._row(
            form,
            tr("settings.appearance_file"),
            open_file,
            tr("settings.tip_appearance_file"),
            tr("settings.appearance_file_hint", path=appearance_path()),
        )

        self._section(form, "settings.sec_interface")
        self._row(
            form, tr("settings.ui_font_size"), self._ui_font_size, tr("settings.tip_ui_font_size")
        )
        self._row(form, None, self._animations, tr("settings.tip_animations"))
        self._section(form, "settings.sec_sidebar")
        self._row(form, None, self._sidebar_compact, tr("settings.tip_sidebar_compact"))
        self._row(
            form,
            tr("settings.sidebar_delay"),
            self._sidebar_delay,
            tr("settings.tip_sidebar_delay"),
        )
        return page

    def _build_editor_page(self) -> QWidget:
        """Options for the font and the writing area."""
        page = QWidget()
        form = _page_form(page)
        self._font_family = QComboBox()
        self._font_family.addItem(tr("settings.default_font"), "")
        for family in QFontDatabase.families():
            self._font_family.addItem(family, family)
        self._font_size = _spin("editor_font_size", suffix=" pt")
        self._show_grid = QCheckBox(tr("settings.show_grid"))
        self._show_line_numbers = QCheckBox(tr("settings.show_line_numbers"))
        self._justify_text = QCheckBox(tr("settings.justify_text"))

        self._section(form, "settings.sec_text")
        self._row(form, tr("settings.font"), self._font_family, tr("settings.tip_font"))
        self._row(form, tr("settings.font_size"), self._font_size, tr("settings.tip_font_size"))
        self._row(
            form,
            None,
            self._justify_text,
            tr("settings.tip_justify"),
            tr("settings.justify_text_hint"),
        )
        self._section(form, "settings.sec_page")
        self._row(
            form,
            None,
            self._show_grid,
            tr("settings.tip_show_grid"),
            tr("settings.show_grid_hint"),
        )
        self._row(form, None, self._show_line_numbers, tr("settings.tip_show_line_numbers"))
        return page

    def _build_behavior_page(self) -> QWidget:
        """Options for autosave and for what Mathix may change in a note."""
        page = QWidget()
        form = _page_form(page)
        self._autosave_ms = _spin("autosave_interval_ms", step=100, suffix=" ms")
        self._auto_align_tables = QCheckBox(tr("settings.auto_align_tables"))
        self._relink_images = QCheckBox(tr("settings.relink_images_on_move"))
        self._show_formula_popup = QCheckBox(tr("settings.show_formula_popup"))
        self._click_to_edit = QCheckBox(tr("settings.click_to_edit"))
        self._attachment_folder = QLineEdit()
        self._attachment_folder.setPlaceholderText(DEFAULT_ATTACHMENT_FOLDER)

        self._section(form, "settings.sec_saving")
        self._row(form, tr("settings.autosave"), self._autosave_ms, tr("settings.tip_autosave"))
        self._section(form, "settings.sec_edits")
        note = QLabel(tr("settings.edits_hint"))
        note.setObjectName("settingsHint")
        note.setWordWrap(True)
        form.addRow(note)
        self._entries.append(
            _Entry(
                self._current_page,
                (note,),
                tr("settings.edits_hint").casefold(),
                self._current_section,
            )
        )
        self._row(
            form,
            None,
            self._auto_align_tables,
            tr("settings.tip_auto_align_tables"),
            tr("settings.auto_align_tables_hint"),
        )
        self._row(form, None, self._relink_images, tr("settings.tip_relink_images"))
        self._section(form, "settings.sec_aids")
        self._row(form, None, self._show_formula_popup, tr("settings.tip_formula_popup"))
        self._row(form, None, self._click_to_edit, tr("settings.tip_click_to_edit"))
        self._section(form, "settings.sec_images")
        self._row(
            form,
            tr("settings.attachment_folder"),
            self._attachment_folder,
            tr("settings.tip_attachment_folder"),
            tr("settings.attachment_folder_hint"),
        )
        return page

    def _build_backup_page(self) -> QWidget:
        """Options for automatic backups."""
        page = QWidget()
        form = _page_form(page)
        self._backup_enabled = QCheckBox(tr("settings.backup_enabled"))
        self._backup_interval = _spin("backup_interval_minutes", suffix=" min")
        self._backup_keep = _spin("backup_keep")
        self._backup_directory = QLineEdit()
        self._backup_directory.setPlaceholderText(str(default_backup_root()))
        open_button = Button(tr("settings.open_folder"))
        open_button.clicked.connect(self._open_backup_folder)
        self._backup_enabled.toggled.connect(self._update_enabled_states)
        self._row(form, None, self._backup_enabled, tr("settings.tip_backup_enabled"))
        self._row(
            form,
            tr("settings.backup_interval"),
            self._backup_interval,
            tr("settings.tip_backup_interval"),
        )
        self._row(
            form, tr("settings.backup_keep"), self._backup_keep, tr("settings.tip_backup_keep")
        )
        self._row(
            form,
            tr("settings.backup_folder"),
            self._folder_row(self._backup_directory, open_button),
            tr("settings.tip_backup_folder"),
        )
        return page

    def _build_preset_combo(self) -> QComboBox:
        """The color scheme list; picking one shows it on the real window at once."""
        self._preset = QComboBox()
        if self._loaded_scheme is None:  # the file holds the user's own colors: show that
            self._preset.addItem(tr("settings.preset_custom"), None)
        for preset in PRESETS:
            self._preset.addItem(preset.name, preset.id)
        self._preset.setCurrentIndex(max(0, self._preset.findData(self._loaded_scheme)))
        self._preset.currentIndexChanged.connect(self._on_scheme_changed)
        return self._preset
