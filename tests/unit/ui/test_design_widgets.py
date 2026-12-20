# SPDX-License-Identifier: GPL-3.0-only
"""The widgets that carry the new design: names for the style sheet, icons, status bar."""

from __future__ import annotations

import sys
import unittest

try:
    from PySide6.QtCore import QFileInfo
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QDockWidget, QToolButton

    from mathix.platform.settings import Settings
    from mathix.ui.dialogs.settings_dialog import SettingsDialog
    from mathix.ui.panels.mathtoolbar import MathToolbarPanel
    from mathix.ui.panels.sidebar import SidebarPanel
    from mathix.ui.resources.icon_art import ICON_NAMES
    from mathix.ui.resources.icons import ThemedFileIcons, app_icon, make_icon
    from mathix.ui.themes.gruvbox import apply_gruvbox_theme
    from mathix.ui.windows.main_window import MainWindow

    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False


@unittest.skipUnless(PYSIDE_AVAILABLE, "PySide6 is not installed in the environment")
class TestDesignWidgets(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def test_theme_applies_a_style_sheet(self) -> None:
        apply_gruvbox_theme(self.app)
        self.assertIn("#sidebarFooter", self.app.styleSheet())

    def test_every_icon_renders(self) -> None:
        for name in ICON_NAMES:
            self.assertFalse(make_icon(name).isNull(), name)
        self.assertFalse(app_icon().isNull())

    def test_file_tree_icons(self) -> None:
        provider = ThemedFileIcons()
        self.assertFalse(provider.icon(QFileInfo("/")).isNull())
        self.assertFalse(provider.icon(QFileInfo("/nonexistent/note.md")).isNull())

    def test_sidebar_footer_has_the_three_actions(self) -> None:
        sidebar = SidebarPanel()
        seen: list[str] = []
        sidebar.open_library_requested.connect(lambda: seen.append("library"))
        sidebar.open_note_requested.connect(lambda: seen.append("note"))
        sidebar.settings_requested.connect(lambda: seen.append("settings"))
        for button in (sidebar.btn_open_library, sidebar.btn_open_note, sidebar.btn_settings):
            self.assertEqual(button.objectName(), "sidebarAction")
            self.assertFalse(button.icon().isNull())
            button.click()
        self.assertEqual(seen, ["library", "note", "settings"])
        sidebar.deleteLater()

    def test_symbols_toggle_in_the_status_bar_follows_the_dock(self) -> None:
        window = MainWindow()
        toggle = window.statusBar().findChild(QToolButton, "statusToggle")
        self.assertIsNotNone(toggle)
        dock = window.findChild(QDockWidget)
        dock.toggleViewAction().setChecked(False)
        self.assertFalse(toggle.isChecked())
        dock.toggleViewAction().setChecked(True)
        self.assertTrue(toggle.isChecked())
        window.deleteLater()

    def test_settings_has_a_markdown_reference_page(self) -> None:
        dialog = SettingsDialog(Settings())
        titles = [dialog._categories.item(i).text() for i in range(dialog._categories.count())]
        self.assertIn("Markdown", titles)
        dialog.deleteLater()

    def test_symbol_panel_uses_style_names(self) -> None:
        panel = MathToolbarPanel()
        self.assertEqual(panel.objectName(), "mathPanel")
        for button in panel.get_favorite_buttons():
            self.assertEqual(button.objectName(), "symbolButton")
        panel.deleteLater()

    def test_main_window_has_status_bar_and_untitled_dock(self) -> None:
        window = MainWindow()
        self.assertIn("No note open", window._status_note.text())
        dock = window.findChild(QDockWidget)
        self.assertIsNotNone(dock.titleBarWidget())
        window.editor.setPlainText("one two three")
        QTest.qWait(500)  # the word count is updated 300 ms after typing stops
        self.assertEqual(window._status_words.text(), "3 words")
        window.deleteLater()


if __name__ == "__main__":
    unittest.main()
