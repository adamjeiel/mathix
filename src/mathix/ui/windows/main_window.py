# SPDX-License-Identifier: GPL-3.0-only
"""Main application window for Mathix.

Composes the sidebar (tree plus the Open Library, Open Note and Settings buttons), the
central markdown editor, the docked math toolbar and the status bar
into a cohesive desktop window conforming to the Gruvbox theme and ui-spec.md.
"""

from __future__ import annotations

import contextlib
from dataclasses import replace
from datetime import datetime
from enum import Enum, auto
from pathlib import Path

from PySide6.QtCore import QFile, QSize, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QToolButton,
    QWidget,
)

from mathix.core.attachments import (
    copy_image_file,
    image_link,
    is_image_name,
    relink_images_after_move,
    resolve_image_target,
    save_image_bytes,
)
from mathix.core.disk_ops import (
    create_folder,
    create_note,
    move_entry,
    rename_entry,
    save_conflict_copy,
    trash_entry,
)
from mathix.core.errors import NoteError
from mathix.core.models import Library
from mathix.core.repositories import JsonLibraryRepository
from mathix.core.services import LibraryService
from mathix.editor.autosave import AutosaveService
from mathix.editor.palette import palette_for
from mathix.editor.widgets import MarkdownEditor
from mathix.i18n import tr
from mathix.math.insertion import MathWrapMode, calculate_symbol_insertion
from mathix.math.symbols.catalog import MathSymbol
from mathix.platform.backup import (
    BackupFailureTracker,
    BackupOutcome,
    default_backup_root,
    run_backup_safely,
)
from mathix.platform.config import load_settings, save_settings
from mathix.platform.paths import config_dir
from mathix.platform.session import is_inside, load_last_note, save_last_note
from mathix.platform.settings import STARTUP_FOLDER, Settings
from mathix.platform.text_file import read_text_file
from mathix.ui.backup_runner import BackupRunner
from mathix.ui.dialogs.onboarding_dialog import OnboardingDialog
from mathix.ui.dialogs.search_dialog import SearchDialog
from mathix.ui.dialogs.settings_dialog import PREVIEW_FIELDS, SettingsDialog
from mathix.ui.panels import MathToolbarPanel, SidebarPanel
from mathix.ui.resources.icons import make_icon
from mathix.ui.themes.active import serif_family
from mathix.ui.themes.appearance import Appearance
from mathix.ui.themes.manager import ThemeManager
from mathix.ui.widgets.compact_sidebar import CompactSidebarHost
from mathix.ui.widgets.empty_state import EmptyStateOverlay
from mathix.ui.widgets.formula_popup_controller import FormulaPopupController
from mathix.ui.widgets.image_viewer import ImageViewer
from mathix.ui.widgets.motion import fade_in, fade_out, set_motion_enabled
from mathix.ui.widgets.spinner import Spinner
from mathix.ui.widgets.status_text import (
    SaveState,
    count_words,
    display_path,
    format_cursor,
    format_words,
    save_badge,
)


class UnsavedChoice(Enum):
    """What the user picked when the text could not be saved on close."""

    RETRY = auto()
    COPY = auto()
    DISCARD = auto()
    CANCEL = auto()


class MainWindow(QMainWindow):
    """Main application window."""

    _closing = False  # True while the close dialog runs (it replaces the save-failed popup)
    _last_save_error = ""
    _image_viewer: ImageViewer | None = None  # created when the first image is opened
    _search_dialog: SearchDialog | None = None  # created on the first Ctrl+Shift+F

    def __init__(self, parent: QWidget | None = None, *, theme: ThemeManager | None = None) -> None:
        super().__init__(parent)

        self._theme = theme  # None in tests that do not care about the theme
        self._save_state: SaveState | None = None
        self.setWindowTitle("Mathix")
        self.resize(1200, 800)

        self._settings: Settings = load_settings()
        self._symlink_warned: set[Path] = set()  # notes already warned about (shown once)

        # Initialize core services
        registry_path = config_dir() / "libraries.json"
        self._library_service = LibraryService(JsonLibraryRepository(registry_path=registry_path))
        self._current_library: Library | None = None
        self._current_note_path: Path | None = None

        # Initialize panels and editor
        self.sidebar = SidebarPanel(self)
        self.editor = MarkdownEditor(self)
        self.math_toolbar = MathToolbarPanel(self)
        self._formula_popup = FormulaPopupController(self.editor)
        self._formula_popup.set_image_resolver(self._resolve_image)
        self.editor.set_attachment_saver(self._save_attachment)

        # Autosave: created once; every edit in the editor is fed to it.
        self._autosave = AutosaveService(debounce_ms=self._settings.autosave_interval_ms)
        self._autosave.save_failed.connect(self._on_save_failed)
        self._autosave.external_change_detected.connect(self._on_external_change)
        self._autosave.set_text_provider(self.editor.toPlainText)  # read only when saving
        self.editor.textChanged.connect(self._on_editor_changed)

        # A click on a symbol inserts it (with the cursor placed and the focus returned)
        self.math_toolbar.symbol_chosen.connect(self._insert_symbol)

        # The sidebar's bottom buttons
        self.sidebar.open_library_requested.connect(self._open_library)
        self.sidebar.open_note_requested.connect(self._open_note)
        self.sidebar.settings_requested.connect(self._open_settings)

        # Clicking a .md file in the sidebar opens it in the editor
        self._connect_sidebar_opening()
        self._connect_file_actions()
        self._start_backup_timer()

        # Compact sidebar: the editor uses the full width and the sidebar floats over
        # its left edge when the mouse touches it (like Zen Browser's compact mode).
        self._sidebar_host = CompactSidebarHost(self.editor, self.sidebar, self)
        self._connect_sidebar_host()

        # Set up dock widget for math toolbar (right side, docked)
        self._math_dock = QDockWidget(tr("main.math_dock"), self)
        self._math_dock.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea)
        self._math_dock.setWidget(self.math_toolbar)
        self._math_dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetClosable
            | QDockWidget.DockWidgetFeature.DockWidgetMovable
        )
        # The panel names itself ('SYMBOLS'); the button in the status bar shows or hides it.
        self._math_dock.setTitleBarWidget(QWidget(self._math_dock))
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._math_dock)

        self.setCentralWidget(self._sidebar_host)

        self._build_status_bar()
        self._build_empty_state()

        # Last: bring back the library from the previous session. The sidebar shows
        # for a moment so the user knows it exists, then tucks itself away.
        if self._theme is not None:
            self.editor.apply_colors(palette_for(self._theme.name))
            self._theme.changed.connect(self._on_theme_changed)
            self._theme.appearance_problems.connect(self._show_appearance_problems)
        self.editor.set_heading_family(serif_family())  # titles in a serif, like a book
        self._apply_settings(self._settings)
        self._sidebar_host.show_sidebar(animated=False)
        self._reopen_last_library()  # opening a library also schedules the sidebar to hide
        self._reopen_last_note()

    # -----------------------------------------------------------------------
    # Status bar
    # -----------------------------------------------------------------------

    def _build_status_bar(self) -> None:
        """Bottom bar: which note is open, whether it is saved, where the cursor is."""
        bar = self.statusBar()
        bar.setSizeGripEnabled(False)
        self._status_note = QLabel(display_path(None, None))
        self._status_note.setObjectName("statusPath")  # shown in the serif font
        self._status_save = QLabel("")
        self._status_save.setTextFormat(Qt.TextFormat.RichText)
        self._status_words = QLabel(format_words(0))
        self._status_cursor = QLabel(format_cursor(1, 1))
        self._status_backup = QLabel(tr("main.backup_warning"))
        self._status_backup.setToolTip(tr("main.backup_warning_tip"))
        self._status_backup.setVisible(False)
        bar.addWidget(self._status_note, 1)
        bar.addPermanentWidget(self._status_backup)
        self._backup_busy = QWidget()
        busy_layout = QHBoxLayout(self._backup_busy)
        busy_layout.setContentsMargins(0, 0, 0, 0)
        busy_layout.setSpacing(4)
        busy_layout.addWidget(Spinner())
        busy_layout.addWidget(QLabel(tr("status.backing_up")))
        self._backup_busy.setVisible(False)
        bar.addPermanentWidget(self._backup_busy)
        self._edit_badge = QToolButton()
        self._edit_badge.setObjectName("editBadge")
        self._edit_badge.setAutoRaise(True)
        self._edit_badge.clicked.connect(lambda: self._open_settings(page="behavior"))
        bar.addPermanentWidget(self._edit_badge)
        for label in (self._status_save, self._status_words, self._status_cursor):
            bar.addPermanentWidget(label)
        bar.addPermanentWidget(self._build_symbols_toggle())

        self.editor.cursor_position_changed.connect(self._update_cursor_status)
        # The word count is recomputed only after a short pause in typing.
        self._words_timer = QTimer(self)
        self._words_timer.setSingleShot(True)
        self._words_timer.setInterval(300)
        self._words_timer.timeout.connect(self._update_words_status)
        self.editor.textChanged.connect(self._words_timer.start)
        self._autosave.dirty_changed.connect(self._on_dirty_status)
        self._autosave.save_finished.connect(lambda _path: self._set_save_state(SaveState.SAVED))
        self._autosave.save_failed.connect(lambda *_: self._set_save_state(SaveState.FAILED))

    def _build_symbols_toggle(self) -> QToolButton:
        """Small button at the right end of the status bar: show or hide the symbol panel."""
        action = self._math_dock.toggleViewAction()
        button = QToolButton()
        self._symbols_toggle = button  # its icon is redrawn when the theme changes
        button.setObjectName("statusToggle")
        button.setIcon(make_icon("symbols"))
        button.setIconSize(QSize(16, 16))
        button.setToolTip(tr("main.symbols_toggle_tip"))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setCheckable(True)
        button.setChecked(action.isChecked())
        button.clicked.connect(lambda _checked=False: self._toggle_symbols())
        action.toggled.connect(button.setChecked)
        return button

    def _toggle_symbols(self) -> None:
        """Show or hide the symbol panel with a soft fade instead of a sudden jump."""
        dock = self._math_dock
        if dock.isVisible():
            fade_out(self.math_toolbar, dock.hide)
        else:
            dock.show()
            fade_in(self.math_toolbar)

    # -----------------------------------------------------------------------
    # Empty state: a friendly card instead of a blank page
    # -----------------------------------------------------------------------

    def _build_empty_state(self) -> None:
        """The card shown over the writing area while no note is open."""
        self._empty_state = EmptyStateOverlay(self.editor.viewport())
        self._empty_state.card.action_clicked.connect(self._on_empty_action)
        self.editor.textChanged.connect(self._refresh_empty_state)
        self._refresh_empty_state()

    def _on_empty_action(self) -> None:
        if self._current_library is None:
            self._open_library()
        else:
            self._new_note_from_shortcut()

    def _refresh_empty_state(self) -> None:
        """Show the card when there is nothing to write in; hide it as soon as there is."""
        empty = self._current_note_path is None and not self.editor.toPlainText().strip()
        if not empty:
            self._empty_state.hide()
        elif self._current_library is None:
            self._empty_state.show_with(
                tr("empty.no_library_title"),
                tr("empty.no_library_hint"),
                tr("sidebar.open_library"),
            )
        else:
            self._empty_state.show_with(
                tr("empty.no_note_title"), tr("empty.no_note_hint"), tr("main.new_note_title")
            )

    def _set_save_state(self, state: SaveState | None) -> None:
        self._save_state = state
        self._status_save.setText("" if state is None else save_badge(state))

    def _on_dirty_status(self, dirty: bool) -> None:
        if dirty:
            self._set_save_state(SaveState.EDITING)

    def _update_cursor_status(self, line: int, column: int) -> None:
        self._status_cursor.setText(format_cursor(line, column))

    def _update_words_status(self) -> None:
        self._status_words.setText(format_words(count_words(self.editor.toPlainText())))

    def _refresh_note_status(self) -> None:
        """Show the open note's path (relative to the library) in the status bar."""
        root = self._current_library.root_path if self._current_library else None
        self._status_note.setText(display_path(self._current_note_path, root))
        if hasattr(self, "_empty_state"):
            self._refresh_empty_state()

    def _open_library(self) -> None:
        """Open a library folder and register it."""
        folder = QFileDialog.getExistingDirectory(self, tr("main.choose_library"), str(Path.home()))
        if not folder:
            return
        try:
            lib = self._library_service.open_library(Path(folder))
            self._activate_library(lib)
        except Exception as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_open_library", error=exc))

    def _activate_library(self, lib: Library) -> None:
        """Make ``lib`` the library shown in the sidebar."""
        self._current_library = lib
        self._refresh_note_status()
        self.sidebar.set_library(lib)
        self.setWindowTitle(f"Mathix - {lib.name}")
        self._sidebar_host.show_sidebar()
        self._sidebar_host.request_hide(2500)

    def _reopen_last_library(self) -> None:
        """At startup, open the library chosen in Settings (the last one, or a fixed folder)."""
        settings = self._settings
        lib: Library | None
        try:
            if settings.startup_mode == STARTUP_FOLDER and Path(settings.startup_folder).is_dir():
                lib = self._library_service.open_library(Path(settings.startup_folder))
            else:
                lib = self._library_service.get_active_library()
        except Exception:  # a broken registry must never block startup
            return
        if lib is not None and lib.root_path.is_dir():
            self._activate_library(lib)

    def _attachment_root(self) -> Path | None:
        """Where ``Anexos`` is: the library root, or the note's folder for a note outside it."""
        note = self._current_note_path
        if note is None:
            return None
        library = self._current_library
        if library is not None and is_inside(note, library.root_path):
            return library.root_path
        return note.parent

    def _save_attachment(self, payload: bytes | Path) -> str | None:
        """Save a pasted image (data or file) in ``Anexos``; return the link for the note."""
        note, root = self._current_note_path, self._attachment_root()
        if note is None or root is None:
            return None
        folder = self._settings.attachment_folder
        try:
            if isinstance(payload, Path):
                if not is_image_name(payload.name):
                    return None
                image = copy_image_file(root, payload, folder)
            else:
                image = save_image_bytes(root, payload, folder_name=folder)
        except (OSError, NoteError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_attach", error=exc))
            return None
        return image_link(note, image)

    def _connect_sidebar_opening(self) -> None:
        """Notes open in the editor; images open at full size in the system viewer."""
        self.sidebar.file_selected.connect(self._open_file)
        self.sidebar.image_selected.connect(self._view_image)

    def _open_search(self) -> None:
        """Ctrl+Shift+F: search the text of every note in the library."""
        root = self._library_root()
        if root is None:
            return
        if self._search_dialog is None:
            self._search_dialog = SearchDialog(self)
            self._search_dialog.open_requested.connect(self._open_search_result)
        selected = self.editor.selected_text().strip()
        self._search_dialog.open_for(root, selected if "\n" not in selected else "")

    def _open_search_result(self, path: str, line: int) -> None:
        """Open the note a search result is in and go to its line."""
        if self._current_note_path != Path(path):
            self._open_file(path)
        if self._current_note_path == Path(path) and line > 0:
            self.editor.goto_line(line)

    def _view_image(self, path: str) -> None:
        """Show an image of the library at full size, in Mathix's own viewer."""
        if self._image_viewer is None:
            self._image_viewer = ImageViewer(self)
        if not self._image_viewer.show_image(Path(path)):
            QMessageBox.warning(self, tr("common.error"), tr("main.error_view_image", path=path))

    def _resolve_image(self, target: str) -> Path | None:
        return resolve_image_target(target, self._current_note_path, self._attachment_root())

    def _reopen_last_note(self) -> None:
        """Open the note that was open last time, if it is still inside the library."""
        last = load_last_note()
        library = self._current_library
        if last is not None and library is not None and is_inside(last, library.root_path):
            self._open_file(str(last))

    def open_path(self, path: Path) -> None:
        """Open a note given from outside (the command line or the file manager)."""
        self._open_file(str(path))

    def _open_note(self) -> None:
        """Choose a .md file and open it in the editor."""
        if self._current_library is None:
            QMessageBox.information(
                self, tr("common.no_library_title"), tr("common.no_library_text")
            )
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            tr("main.open_note_title"),
            str(self._current_library.root_path),
            tr("main.open_note_filter"),
        )
        if file_path:
            self._open_file(file_path)

    def _open_file(self, file_path: str) -> None:
        """Load a .md file into the editor and attach autosave to it."""
        path = Path(file_path)
        try:
            content, text_format = read_text_file(path)
        except (OSError, UnicodeDecodeError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_open_note", error=exc))
            return
        # Order matters. First save what was typed in the current note: if that fails,
        # stay on it (the text is still pending). Then load the new text with no target
        # attached (so it is not written anywhere), then attach the new file.
        if not self._flush_pending() or not self._autosave.set_target(None):
            return
        # A note that is a symbolic link is shown read-only: writing "through" it would
        # change a file elsewhere (or be refused). The warning appears once per note.
        read_only = path.is_symlink()
        self.editor.setReadOnly(read_only)
        self.editor.setPlainText(content)
        self._autosave.set_target(None if read_only else path, text_format)
        if read_only and path not in self._symlink_warned:
            self._symlink_warned.add(path)
            QMessageBox.information(
                self, tr("main.symlink_title"), tr("main.symlink_text", name=path.name)
            )
        self._current_note_path = path
        save_last_note(path)
        self.setWindowTitle(f"Mathix - {path.name}")
        self._refresh_note_status()
        self._set_save_state(SaveState.SAVED)

    def _on_editor_changed(self) -> None:
        """Tell autosave that the text changed (it reads the text only when saving)."""
        self._autosave.on_edited()

    def _insert_symbol(self, symbol: MathSymbol) -> None:
        """Insert a symbol from the toolbar: place the cursor in its first slot.

        With text selected and a ``{}`` slot in the symbol, the selection goes inside it
        (``\\sqrt{}`` becomes ``\\sqrt{x}``). Otherwise the selection is kept and the
        symbol goes right after it.
        """
        selected = self.editor.selected_text()
        wraps = bool(selected.strip()) and "{}" in symbol.latex_snippet
        result = calculate_symbol_insertion(symbol, MathWrapMode.RAW, selected if wraps else "")
        back = 0 if wraps else max(-result.cursor_offset_from_end, 0)
        self.editor.insert_snippet(result.text_to_insert, cursor_back=back, replace_selection=wraps)

    def _connect_sidebar_host(self) -> None:
        """Typing hides the floating sidebar, Ctrl+\\ toggles it, its width is remembered."""
        self.editor.textChanged.connect(self._sidebar_host.request_hide)
        self._toggle_sidebar_shortcut = QShortcut(QKeySequence("Ctrl+\\"), self)
        self._toggle_sidebar_shortcut.activated.connect(self._sidebar_host.toggle_sidebar)
        self._sidebar_host.width_changed.connect(self._remember_sidebar_width)

    def _remember_sidebar_width(self, width: int) -> None:
        """The user dragged the sidebar edge: keep the new width for the next start."""
        self._settings = replace(self._settings, sidebar_width=width)
        # A width that can not be remembered is not worth a message box.
        with contextlib.suppress(OSError):
            save_settings(self._settings)

    def _open_settings(self, page: str = "general") -> None:
        """Open the Settings window (on ``page``); save and apply the changes on OK."""
        dialog = SettingsDialog(self._settings, self, preview=self, initial_page=page)
        if not dialog.exec():
            return
        new_settings = dialog.result_settings()
        try:
            save_settings(new_settings)
        except OSError as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_save_settings", error=exc))
        language_changed = new_settings.language != self._settings.language
        self._settings = new_settings
        self._apply_settings(new_settings)
        if language_changed:  # texts are chosen at start-up, so the change waits for a restart
            QMessageBox.information(
                self, tr("main.language_restart_title"), tr("main.language_restart_text")
            )

    def _refresh_edit_badge(self, settings: Settings) -> None:
        """Status bar: say plainly whether Mathix may change notes by itself."""
        allowed = settings.auto_align_tables or settings.relink_images_on_move
        self._edit_badge.setText(tr("status.edits_on" if allowed else "status.edits_off"))
        self._edit_badge.setToolTip(
            tr("status.edits_on_tip" if allowed else "status.edits_off_tip")
        )
        self._edit_badge.setProperty("consent", "on" if allowed else "off")
        style = self._edit_badge.style()
        style.unpolish(self._edit_badge)
        style.polish(self._edit_badge)

    def run_onboarding_if_needed(self) -> bool:
        """First run only: ask the welcome questions and remember the answers.

        Returns ``True`` when the window was shown. It is never shown again afterwards, even
        if the user skipped it.
        """
        if self._settings.onboarding_done:
            return False
        dialog = OnboardingDialog(self)
        dialog.exec()
        new_settings = dialog.apply_to(self._settings)
        try:
            save_settings(new_settings)
        except OSError as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_save_settings", error=exc))
        self._settings = new_settings
        self._apply_settings(new_settings)
        dialog.deleteLater()
        return True

    def preview_settings(self, settings: Settings) -> None:
        """Settings window: show the look-related values on this window (nothing is saved)."""
        visual = {name: getattr(settings, name) for name in PREVIEW_FIELDS}
        self._apply_settings(replace(self._settings, **visual))

    def preview_appearance(self, appearance: Appearance | None) -> None:
        """Settings window: show a color scheme on screen; ``None`` returns to the file."""
        if self._theme is not None:
            self._theme.preview_appearance(appearance)

    def _show_appearance_problems(self, problems: list[str]) -> None:
        """The appearance file was saved with mistakes: say which lines were ignored."""
        shown = "\n".join(f"- {problem}" for problem in problems[:12])
        if len(problems) > 12:
            shown += "\n..."
        QMessageBox.warning(
            self, tr("appearance.problems_title"), tr("appearance.problems_text", problems=shown)
        )

    def _on_theme_changed(self, name: str) -> None:
        """The theme switched while the app runs: redraw what Qt does not restyle by itself."""
        self.editor.apply_colors(palette_for(name))
        self.sidebar.refresh_theme()
        self._sidebar_host.refresh_theme()
        self._symbols_toggle.setIcon(make_icon("symbols"))
        self._set_save_state(self._save_state)  # the badge colors come from the theme
        self._formula_popup.hide()  # the next formula is drawn in the new text color

    def _apply_settings(self, settings: Settings) -> None:
        """Make the whole window follow ``settings`` (used at startup and after OK)."""
        app = QApplication.instance()
        if isinstance(app, QApplication):
            interface_font = QFont(app.font())
            interface_font.setPointSize(settings.ui_font_size)
            app.setFont(interface_font)
        if self._theme is not None:
            self._theme.set_setting(settings.theme)  # switches now if the result changes
        self.editor.apply_font(settings.editor_font_family, settings.editor_font_size)
        self.editor.set_grid_enabled(settings.show_grid)
        self.editor.set_line_numbers_visible(settings.show_line_numbers)
        self.editor.set_justified(settings.justify_text)
        self.editor.set_auto_align_tables(settings.auto_align_tables)
        self._refresh_edit_badge(settings)
        set_motion_enabled(settings.animations)
        self._sidebar_host.set_animated(settings.animations)
        self._formula_popup.set_enabled(settings.show_formula_popup)
        self._autosave.set_debounce_ms(settings.autosave_interval_ms)
        self._sidebar_host.set_hide_delay(settings.sidebar_hide_delay_ms)
        self._sidebar_host.set_sidebar_width(settings.sidebar_width)
        self._sidebar_host.set_compact(settings.sidebar_compact)
        self._apply_backup_settings(settings)

    # -----------------------------------------------------------------------
    # Create / rename / delete notes and folders
    # -----------------------------------------------------------------------

    def _connect_file_actions(self) -> None:
        """Wire create/rename/delete (sidebar menu, F2, Del) and Ctrl+N."""
        self.sidebar.new_note_requested.connect(self._new_note)
        self.sidebar.new_folder_requested.connect(self._new_folder)
        self.sidebar.rename_requested.connect(self._rename_entry)
        self.sidebar.delete_requested.connect(self._delete_entry)
        self.sidebar.move_requested.connect(self._move_entries)
        self._new_note_shortcut = QShortcut(QKeySequence.StandardKey.New, self)
        self._new_note_shortcut.activated.connect(self._new_note_from_shortcut)
        self._find_shortcut = QShortcut(QKeySequence.StandardKey.Find, self)
        self._find_shortcut.activated.connect(self.editor.show_find)
        self._search_shortcut = QShortcut(QKeySequence("Ctrl+Shift+F"), self)
        self._search_shortcut.activated.connect(self._open_search)
        self._save_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        self._save_shortcut.activated.connect(self._save_now)

    def _start_backup_timer(self) -> None:
        """Back up the open library every few minutes (only if notes changed)."""
        self._backup_timer = QTimer(self)
        self._backup_timer.timeout.connect(self._run_backup)
        self._backup_runner = BackupRunner(self)
        self._backup_runner.finished.connect(self._on_backup_finished)
        self._backup_failures = BackupFailureTracker()
        self._apply_backup_settings(self._settings)

    def _apply_backup_settings(self, settings: Settings) -> None:
        """Start, stop or retime the periodic backup according to the settings."""
        self._backup_timer.setInterval(settings.backup_interval_minutes * 60 * 1000)
        if settings.backup_enabled:
            self._backup_timer.start()
        else:
            self._backup_timer.stop()

    def _backup_target(self) -> tuple[Path, Path, int] | None:
        """(library, backup folder, how many to keep), or None when backups are off."""
        if self._current_library is None or not self._settings.backup_enabled:
            return None
        settings = self._settings
        folder = Path(settings.backup_directory).expanduser() if settings.backup_directory else None
        return (
            self._current_library.root_path,
            folder or default_backup_root(),
            settings.backup_keep,
        )

    def _run_backup(self) -> None:
        """Periodic backup, in a worker thread. Failures are logged and shown in the status bar."""
        target = self._backup_target()
        if target is not None:
            self._backup_busy.setVisible(self._backup_runner.start(*target))

    def _on_backup_finished(self, outcome: BackupOutcome) -> None:
        """Show a small warning in the status bar while backups keep failing."""
        self._backup_busy.setVisible(False)
        self._status_backup.setVisible(self._backup_failures.record(ok=outcome.ok))

    def _run_final_backup(self) -> None:
        """Last safety copy when closing: waits for a running backup, then runs one here."""
        self._backup_runner.wait()
        target = self._backup_target()
        if target is not None:
            run_backup_safely(*target[:2], keep=target[2])  # logs its own failures

    def _flush_pending(self) -> bool:
        """Write the typed text now. False means it is still unsaved (the caller must stop)."""
        if not self._autosave.is_dirty:
            return True
        return self._autosave.save_immediately()

    def _save_now(self) -> None:
        """Ctrl+S: write pending changes immediately instead of waiting for autosave."""
        if self._autosave.is_dirty:
            self._autosave.save_immediately()

    def _library_root(self) -> Path | None:
        """Root of the open library, or tell the user to open one."""
        if self._current_library is None:
            QMessageBox.information(
                self, tr("common.no_library_title"), tr("common.no_library_text")
            )
            return None
        return self._current_library.root_path

    def _ask_name(self, title: str, label: str, text: str = "") -> str | None:
        """Ask the user for a name; None if they cancelled."""
        name, accepted = QInputDialog.getText(self, title, label, text=text)
        return name if accepted else None

    def _new_note_from_shortcut(self) -> None:
        """Ctrl+N: new note in the folder selected in the sidebar (or the root)."""
        root = self._library_root()
        if root is not None:
            self._new_note(str(self.sidebar.selected_folder() or root))

    def _new_note(self, folder: str) -> None:
        """Create a note in ``folder`` and open it."""
        root = self._library_root()
        title = self._ask_name(tr("main.new_note_title"), tr("main.new_note_label"))
        if root is None or title is None:
            return
        try:
            path = create_note(Path(folder), title, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_create_note", error=exc))
            return
        self.sidebar.expand_folder(path.parent)
        self._open_file(str(path))

    def _new_folder(self, folder: str) -> None:
        """Create a sub-folder in ``folder``."""
        root = self._library_root()
        name = self._ask_name(tr("main.new_folder_title"), tr("main.new_folder_label"))
        if root is None or name is None:
            return
        try:
            created = create_folder(Path(folder), name, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_create_folder", error=exc))
            return
        self.sidebar.expand_folder(created.parent)

    def _affects_open_note(self, path: Path) -> bool:
        """True if the open note is ``path`` or lives inside the folder ``path``."""
        current = self._current_note_path
        return current is not None and (current == path or path in current.parents)

    def _rename_entry(self, path_str: str) -> None:
        """Rename a note or folder, keeping the open note attached to autosave."""
        root = self._library_root()
        path = Path(path_str)
        old_name = path.stem if path.is_file() else path.name
        new_name = self._ask_name(tr("main.rename_title"), tr("main.rename_label"), old_name)
        if root is None or new_name is None or new_name.strip() == old_name:
            return
        affects_open = self._affects_open_note(path)
        if affects_open and not self._flush_pending():
            return  # the text is not on disk yet: renaming now could lose it
        try:
            new_path = rename_entry(path, new_name, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_rename", error=exc))
            return
        if affects_open and self._current_note_path is not None:
            new_open = new_path / self._current_note_path.relative_to(path)
            self._autosave.set_target(new_open)
            self._current_note_path = new_open
            self._refresh_note_status()
            self.setWindowTitle(f"Mathix - {new_open.name}")

    def _move_entries(self, paths: list[str], folder: str) -> None:
        """Drag and drop in the sidebar: move notes and folders into ``folder``.

        Each item is moved with the safe disk operation (never overwrites, stays inside the
        library). The open note is kept attached to autosave, and the image links of moved
        notes are adjusted so their pictures still show. A problem with one item is
        reported and the others still move.
        """
        root = self._library_root()
        if root is None:
            return
        destination = Path(folder)
        moving = [Path(text) for text in paths]
        # An item whose parent folder is also being moved comes along with it already.
        moving = [path for path in moving if not any(other in path.parents for other in moving)]
        for path in moving:
            self._move_one(path, destination, root)
        self.sidebar.expand_folder(destination)

    def _move_one(self, path: Path, destination: Path, root: Path) -> None:
        """Move one item (see ``_move_entries``); shows a message when it can not."""
        affects_open = self._affects_open_note(path)
        if affects_open and not self._flush_pending():
            return  # the text is not on disk yet: moving now could lose it
        open_path = self._current_note_path
        if affects_open:
            self._autosave.set_target(None)  # no write may land on the old place meanwhile
        relinked = 0
        try:
            new_path = move_entry(path, destination, library_root=root)
            if new_path != path:
                if self._settings.relink_images_on_move:  # only with the user's permission
                    relinked = relink_images_after_move(path, new_path, root)
                elif relink_images_after_move(path, new_path, root, dry_run=True):
                    self.statusBar().showMessage(tr("main.move_links_kept"), 10_000)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_move", error=exc))
            if affects_open and open_path is not None and open_path.exists():
                self._autosave.set_target(open_path)  # nothing moved: re-attach
            elif affects_open and open_path is not None:
                # The move happened but the links could not be adjusted: follow the note.
                self._follow_moved_note(path, destination / path.name, open_path)
            return
        if affects_open and open_path is not None:
            self._follow_moved_note(path, new_path, open_path, reload=relinked > 0)

    def _follow_moved_note(
        self, old_item: Path, new_item: Path, open_path: Path, *, reload: bool = False
    ) -> None:
        """Keep the open note attached to autosave after it (or its folder) moved.

        With ``reload`` the note is read again from disk, because its image links were just
        rewritten there and the editor must not save its old text over them.
        """
        new_open = new_item / open_path.relative_to(old_item) if old_item.is_dir() else new_item
        if reload:
            self._open_file(str(new_open))
            return
        self._autosave.set_target(new_open)
        self._current_note_path = new_open
        self._refresh_note_status()
        self.setWindowTitle(f"Mathix - {new_open.name}")

    @staticmethod
    def _move_to_trash(path: str) -> bool:
        """Move to the system trash with Qt. Returns True on success."""
        result = QFile.moveToTrash(path)
        # Some PySide6 versions return (ok, new_path) instead of just ok.
        return bool(result[0]) if isinstance(result, tuple) else bool(result)

    def _delete_entry(self, path_str: str) -> None:
        """Move a note or folder to the trash (asks first; never permanent)."""
        root = self._library_root()
        path = Path(path_str)
        if root is None:
            return
        question = "main.trash_question_folder" if path.is_dir() else "main.trash_question_note"
        answer = QMessageBox.question(
            self,
            tr("main.trash_title"),
            tr(question, name=path.name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        affects_open = self._affects_open_note(path)
        open_path = self._current_note_path
        if affects_open:
            if not self._flush_pending():
                return  # keep the note and its unsaved text instead of trashing it
            self._autosave.set_target(None)  # stop autosave from recreating the file
        try:
            trash_entry(path, self._move_to_trash, library_root=root)
        except (NoteError, OSError) as exc:
            QMessageBox.warning(self, tr("common.error"), tr("main.error_delete", error=exc))
            if affects_open:
                self._autosave.set_target(open_path)  # nothing was deleted: re-attach
            return
        if affects_open:
            self.editor.setPlainText("")  # autosave has no target, so nothing is written
            self._current_note_path = None
            self._refresh_note_status()
            self._set_save_state(None)
            name = self._current_library.name if self._current_library else "Mathix"
            self.setWindowTitle(f"Mathix - {name}")

    # -----------------------------------------------------------------------
    # Autosave integration
    # -----------------------------------------------------------------------

    def _on_save_failed(self, path: Path, error: str) -> None:
        """Show error when autosave fails."""
        self._last_save_error = error
        if self._closing:
            return  # the close dialog explains it and offers choices
        QMessageBox.critical(
            self,
            tr("main.save_failed_title"),
            tr("main.save_failed_text", name=path.name, error=error),
        )

    def _on_external_change(self, path: Path) -> None:
        """The open note changed on disk: let the user choose, without losing text."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(tr("main.conflict_title"))
        box.setText(tr("main.conflict_text", name=path.name))
        box.setInformativeText(tr("main.conflict_info"))
        overwrite = box.addButton(
            tr("main.conflict_overwrite"), QMessageBox.ButtonRole.DestructiveRole
        )
        keep_copy = box.addButton(tr("main.conflict_keep_copy"), QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(keep_copy)  # the non-destructive choice
        box.setEscapeButton(keep_copy)
        box.exec()
        if box.clickedButton() is overwrite:
            self._autosave.keep_my_version()
            return
        content = self._autosave.pending_content or ""
        stamp = datetime.now().strftime("%Y-%m-%d %H%M%S")
        try:
            save_conflict_copy(path, content, stamp=stamp)
        except OSError as exc:
            QMessageBox.critical(self, tr("common.error"), tr("main.error_save_copy", error=exc))
            return  # conflict stays open, so nothing is dropped
        self._autosave.discard_pending()
        self._open_file(str(path))

    def _ask_unsaved_choice(self, name: str, error: str) -> UnsavedChoice:
        """Ask what to do with text that could not be saved before closing."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(tr("main.unsaved_title"))
        box.setText(tr("main.unsaved_text", name=name))
        box.setInformativeText(tr("main.unsaved_info", error=error))
        retry = box.addButton(tr("main.unsaved_retry"), QMessageBox.ButtonRole.AcceptRole)
        copy = box.addButton(tr("main.unsaved_copy"), QMessageBox.ButtonRole.ActionRole)
        discard = box.addButton(tr("main.unsaved_discard"), QMessageBox.ButtonRole.DestructiveRole)
        cancel = box.addButton(tr("main.unsaved_cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(cancel)  # the safe choice: stay and keep the text
        box.setEscapeButton(cancel)
        box.exec()
        clicked = box.clickedButton()
        if clicked is retry:
            return UnsavedChoice.RETRY
        if clicked is copy:
            return UnsavedChoice.COPY
        if clicked is discard:
            return UnsavedChoice.DISCARD
        return UnsavedChoice.CANCEL

    def _may_close(self) -> bool:
        """Save the typed text; if that is impossible, let the user decide. False = stay open."""
        if not self._autosave.is_dirty:
            return True
        path = self._current_note_path
        name = path.name if path is not None else ""
        self._closing = True
        try:
            while True:
                if self._autosave.save_immediately():
                    return True
                choice = self._ask_unsaved_choice(name, self._last_save_error)
                if choice is UnsavedChoice.CANCEL:
                    return False
                if choice is UnsavedChoice.DISCARD:
                    self._autosave.discard_pending()
                    return True
                if choice is UnsavedChoice.COPY and path is not None:
                    stamp = datetime.now().strftime("%Y-%m-%d %H%M%S")
                    try:
                        save_conflict_copy(path, self._autosave.pending_content or "", stamp=stamp)
                    except OSError as exc:
                        QMessageBox.critical(
                            self, tr("common.error"), tr("main.error_save_copy", error=exc)
                        )
                        continue  # nothing was dropped; ask again
                    self._autosave.discard_pending()
                    return True
                # RETRY: loop and try to save again
        finally:
            self._closing = False

    def closeEvent(self, event: QCloseEvent) -> None:
        """Save pending changes before closing; stay open if they cannot be saved."""
        if not self._may_close():
            event.ignore()
            return
        self._run_final_backup()  # last safety copy before leaving
        super().closeEvent(event)
