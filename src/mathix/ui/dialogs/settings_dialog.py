# SPDX-License-Identifier: GPL-3.0-only
"""The Settings window: categories on the left, options on the right."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFontDatabase
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStackedWidget,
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
    Settings,
    clean_attachment_folder,
)
from mathix.ui.themes.appearance import appearance_path, ensure_appearance_file
from mathix.ui.themes.presets import (
    PRESETS,
    apply_preset,
    backup_path,
    current_preset_id,
    preset_by_id,
)
from mathix.ui.themes.resolve import THEME_CHOICES
from mathix.ui.widgets.cheatsheet_html import cheatsheet_html


def _page_form(page: QWidget) -> QFormLayout:
    """The form of one settings page, with roomy, consistent spacing."""
    form = QFormLayout(page)
    form.setContentsMargins(0, 0, 0, 0)
    form.setHorizontalSpacing(20)
    form.setVerticalSpacing(14)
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


class SettingsDialog(QDialog):
    """Edit a ``Settings`` value. Read the result with ``result_settings()``."""

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("settings.title"))
        self.resize(760, 500)
        self.setMinimumSize(640, 420)

        self._categories = QListWidget()
        self._categories.setFixedWidth(150)
        self._pages = QStackedWidget()
        for title, build in (
            (tr("settings.cat_general"), self._build_general_page),
            (tr("settings.cat_editor"), self._build_editor_page),
            (tr("settings.cat_appearance"), self._build_appearance_page),
            (tr("settings.cat_backup"), self._build_backup_page),
            (tr("settings.cat_markdown"), self._build_markdown_page),
        ):
            self._categories.addItem(title)
            self._pages.addWidget(self._with_title(title, build()))
        self._categories.currentRowChanged.connect(self._pages.setCurrentIndex)
        self._categories.setCurrentRow(0)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.RestoreDefaults
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(
            lambda: self.set_values(Settings())
        )

        # Left column (categories) touches the window edge; the page and the buttons
        # sit inside a padded area on the right.
        right = QVBoxLayout()
        right.setContentsMargins(24, 20, 24, 16)
        right.setSpacing(16)
        right.addWidget(self._pages, stretch=1)
        right.addWidget(buttons)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._categories)
        layout.addLayout(right, stretch=1)

        self.set_values(settings)

    # -----------------------------------------------------------------------
    # Pages
    # -----------------------------------------------------------------------

    @staticmethod
    def _with_title(title: str, page: QWidget) -> QWidget:
        """A settings page under its title (the title is set in the serif font)."""
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        label = QLabel(title)
        label.setObjectName("settingsPageTitle")
        layout.addWidget(label)
        layout.addWidget(page, stretch=1)
        return holder

    def _folder_row(self, line: QLineEdit, *extra: QPushButton) -> QWidget:
        """A text box with a "Browse..." button (and optional extra buttons)."""
        browse = QPushButton(tr("settings.browse"))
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
        form.addRow(tr("settings.when_starts"), self._startup_mode)
        form.addRow(tr("settings.library_folder"), self._startup_folder_row)
        form.addRow(tr("settings.language"), self._language)
        note = QLabel(tr("settings.language_note"))
        note.setObjectName("settingsHint")
        form.addRow("", note)
        return page

    def _build_editor_page(self) -> QWidget:
        page = QWidget()
        form = _page_form(page)
        self._font_family = QComboBox()
        self._font_family.addItem(tr("settings.default_font"), "")
        for family in QFontDatabase.families():
            self._font_family.addItem(family, family)
        self._font_size = _spin("editor_font_size", suffix=" pt")
        self._autosave_ms = _spin("autosave_interval_ms", step=100, suffix=" ms")
        self._show_grid = QCheckBox(tr("settings.show_grid"))
        self._show_line_numbers = QCheckBox(tr("settings.show_line_numbers"))
        self._show_formula_popup = QCheckBox(tr("settings.show_formula_popup"))
        form.addRow(tr("settings.font"), self._font_family)
        form.addRow(tr("settings.font_size"), self._font_size)
        form.addRow(tr("settings.autosave"), self._autosave_ms)
        form.addRow(self._show_grid)
        grid_hint = QLabel(tr("settings.show_grid_hint"))
        grid_hint.setObjectName("settingsHint")
        grid_hint.setWordWrap(True)
        form.addRow(grid_hint)
        form.addRow(self._show_line_numbers)
        form.addRow(self._show_formula_popup)
        self._attachment_folder = QLineEdit()
        self._attachment_folder.setPlaceholderText(DEFAULT_ATTACHMENT_FOLDER)
        form.addRow(tr("settings.attachment_folder"), self._attachment_folder)
        attachment_hint = QLabel(tr("settings.attachment_folder_hint"))
        attachment_hint.setObjectName("settingsHint")
        attachment_hint.setWordWrap(True)
        form.addRow(attachment_hint)
        return page

    def _build_appearance_page(self) -> QWidget:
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
        self._sidebar_compact = QCheckBox(tr("settings.sidebar_compact"))
        self._sidebar_delay = _spin("sidebar_hide_delay_ms", step=100, suffix=" ms")
        self._sidebar_compact.toggled.connect(self._update_enabled_states)
        form.addRow(tr("settings.theme"), self._theme)
        form.addRow(tr("settings.ui_font_size"), self._ui_font_size)
        form.addRow(self._sidebar_compact)
        form.addRow(tr("settings.sidebar_delay"), self._sidebar_delay)
        form.addRow(tr("settings.preset"), self._build_preset_row())
        open_file = QPushButton(tr("settings.appearance_open_file"))
        open_file.clicked.connect(self._open_appearance_file)
        form.addRow(tr("settings.appearance_file"), open_file)
        file_hint = QLabel(tr("settings.appearance_file_hint", path=appearance_path()))
        file_hint.setObjectName("settingsHint")
        file_hint.setWordWrap(True)
        file_hint.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(file_hint)
        return page

    def _build_preset_row(self) -> QWidget:
        """The color scheme list with its Apply button (this acts at once, not on OK)."""
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        self._preset = QComboBox()
        current = current_preset_id()
        if current is None:  # the file holds the user's own colors: show that, change nothing
            self._preset.addItem(tr("settings.preset_custom"), None)
        for preset in PRESETS:
            self._preset.addItem(preset.name, preset.id)
        self._preset.setCurrentIndex(max(0, self._preset.findData(current)))
        apply_button = QPushButton(tr("settings.preset_apply"))
        apply_button.clicked.connect(self._apply_preset)
        layout.addWidget(self._preset, 1)
        layout.addWidget(apply_button)
        return row

    def _apply_preset(self) -> None:
        """Write the chosen color scheme as the appearance file; Mathix repaints by itself."""
        preset_id = self._preset.currentData()
        if preset_id is None:  # the "custom" entry stands for the file as it is
            return
        preset = preset_by_id(preset_id)
        path = appearance_path()
        if path.exists() and current_preset_id(path) is None:  # the user's own edits would go
            answer = QMessageBox.question(
                self,
                tr("settings.preset"),
                tr("settings.preset_confirm", name=preset.name, backup=backup_path(path).name),
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            apply_preset(preset.id, path)
        except OSError as exc:
            QMessageBox.warning(self, tr("common.error"), tr("settings.preset_error", error=exc))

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

    def _build_backup_page(self) -> QWidget:
        page = QWidget()
        form = _page_form(page)
        self._backup_enabled = QCheckBox(tr("settings.backup_enabled"))
        self._backup_interval = _spin("backup_interval_minutes", suffix=" min")
        self._backup_keep = _spin("backup_keep")
        self._backup_directory = QLineEdit()
        self._backup_directory.setPlaceholderText(str(default_backup_root()))
        open_button = QPushButton(tr("settings.open_folder"))
        open_button.clicked.connect(self._open_backup_folder)
        self._backup_enabled.toggled.connect(self._update_enabled_states)
        form.addRow(self._backup_enabled)
        form.addRow(tr("settings.backup_interval"), self._backup_interval)
        form.addRow(tr("settings.backup_keep"), self._backup_keep)
        form.addRow(
            tr("settings.backup_folder"), self._folder_row(self._backup_directory, open_button)
        )
        return page

    def _open_backup_folder(self) -> None:
        folder = Path(self._backup_directory.text().strip() or default_backup_root())
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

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
        self._select(self._startup_mode, settings.startup_mode)
        self._startup_folder.setText(settings.startup_folder)
        self._select(self._language, settings.language)
        self._select(self._theme, settings.theme)
        self._select(self._font_family, settings.editor_font_family)
        self._font_size.setValue(settings.editor_font_size)
        self._autosave_ms.setValue(settings.autosave_interval_ms)
        self._show_grid.setChecked(settings.show_grid)
        self._show_line_numbers.setChecked(settings.show_line_numbers)
        self._show_formula_popup.setChecked(settings.show_formula_popup)
        self._attachment_folder.setText(settings.attachment_folder)
        self._ui_font_size.setValue(settings.ui_font_size)
        self._sidebar_compact.setChecked(settings.sidebar_compact)
        self._sidebar_delay.setValue(settings.sidebar_hide_delay_ms)
        self._backup_enabled.setChecked(settings.backup_enabled)
        self._backup_interval.setValue(settings.backup_interval_minutes)
        self._backup_keep.setValue(settings.backup_keep)
        self._backup_directory.setText(settings.backup_directory)
        self._update_enabled_states()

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
        super().accept()

    def result_settings(self) -> Settings:
        """The settings the controls currently show."""
        return Settings(
            startup_mode=self._startup_mode.currentData(),
            startup_folder=self._startup_folder.text().strip(),
            language=self._language.currentData(),
            theme=self._theme.currentData(),
            editor_font_family=self._font_family.currentData() or "",
            editor_font_size=self._font_size.value(),
            autosave_interval_ms=self._autosave_ms.value(),
            show_grid=self._show_grid.isChecked(),
            show_line_numbers=self._show_line_numbers.isChecked(),
            show_formula_popup=self._show_formula_popup.isChecked(),
            attachment_folder=clean_attachment_folder(self._attachment_folder.text()),
            ui_font_size=self._ui_font_size.value(),
            sidebar_compact=self._sidebar_compact.isChecked(),
            sidebar_hide_delay_ms=self._sidebar_delay.value(),
            backup_enabled=self._backup_enabled.isChecked(),
            backup_interval_minutes=self._backup_interval.value(),
            backup_keep=self._backup_keep.value(),
            backup_directory=self._backup_directory.text().strip(),
        )
