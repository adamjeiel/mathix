# SPDX-License-Identifier: GPL-3.0-only
"""Builds the application-wide Qt style sheet (QSS) from the design tokens.

Widgets opt in by object name (``#sidebarFooter``, ``#symbolButton``...), so the rules here
never leak onto widgets that style themselves, such as the Markdown editor.
Qt style sheets are CSS-like but limited: no shadows, transitions or custom
properties, which is why every value is filled in by Python below.
"""

from __future__ import annotations

from mathix.ui.themes.tokens import Tokens


def build_stylesheet(t: Tokens, serif: str = "serif", interface: str = "Helvetica") -> str:
    """Return the full QSS text for ``t``.

    ``serif`` is the font family of the titles and ``interface`` the one of the other text.
    """
    sections = (
        _base_rules(t, interface),
        _buttons_rules(t),
        _symbol_palette_rules(t, serif),
        _sidebar_and_file_tree_rules(t, serif),
        _settings_window_lists_rules(t, serif),
        _read_only_text_rules(),
        _inputs_rules(t),
        _menus_and_tooltips_rules(t),
        _empty_states_rules(t, serif),
        _formula_popup_rules(t),
        _status_bar_rules(t, serif),
        _scroll_bars_rules(t),
    )
    return "\n" + "".join(sections)


def _base_rules(t: Tokens, interface: str) -> str:
    """Rules for: base."""
    return f"""/* ---- Base ---- */
QMainWindow, QDialog {{ background-color: {t.canvas}; }}
QWidget {{ color: {t.text}; font-family: '{interface}'; }}
QWidget:disabled {{ color: {t.text_muted}; }}
QLabel {{ background: transparent; }}
QMainWindow::separator {{ background: {t.border}; width: 1px; height: 1px; }}
QDockWidget {{ border: none; }}

"""


def _buttons_rules(t: Tokens) -> str:
    """Rules for: buttons."""
    return f"""/* ---- Buttons ---- */
QPushButton {{
    background-color: {t.raised};
    border: 1px solid {t.border};
    border-radius: {t.radius_small}px;
    padding: 6px 14px;
}}
QPushButton:hover {{ background-color: {t.raised_hover}; }}
QPushButton:pressed {{ background-color: {t.raised_hover}; }}
QPushButton:focus {{ border-color: {t.accent}; }}
QPushButton:disabled {{ color: {t.text_muted}; background-color: {t.panel}; }}
QPushButton:default {{
    background-color: {t.accent};
    border-color: {t.accent};
    color: {t.on_accent};
    font-weight: 600;
}}
QPushButton:default:hover {{ background-color: {t.text_strong}; border-color: {t.text_strong}; }}
QPushButton:default:disabled {{
    background-color: {t.panel};
    border-color: {t.border};
    color: {t.text_muted};
    font-weight: normal;
}}

QToolButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: {t.radius_small}px;
    padding: 6px 10px;
}}
QToolButton:hover {{ background-color: {t.raised}; }}
QToolButton:pressed {{ background-color: {t.raised_hover}; }}
QToolButton:checked {{
    background-color: {t.accent_soft};
    border-color: {t.accent};
    color: {t.text_strong};
}}
QToolButton:focus {{ border-color: {t.accent}; }}

"""


def _symbol_palette_rules(t: Tokens, serif: str) -> str:
    """Rules for: symbol palette."""
    return f"""/* ---- Symbol palette ---- */
#mathPanel {{
    background-color: {t.chrome};
    border-left: 1px solid {t.border};
}}
#panelTitle {{
    color: {t.title};
    font-family: '{serif}';
    font-size: 19px;
    font-weight: 600;
    padding: 2px 2px 8px 2px;
}}
#settingsPageTitle {{
    color: {t.title};
    font-family: '{serif}';
    font-size: 21px;
    font-weight: 600;
    padding-bottom: 6px;
}}
#settingsHint {{
    color: {t.text_muted};
    font-size: 11px;
}}
#settingsGroup {{
    color: {t.text_muted};
    font-size: 12px;
    font-weight: 600;
    padding-top: 8px;
}}
#symbolButton {{
    background-color: {t.panel};
    border: 1px solid {t.border};
    border-radius: {t.radius}px;
    padding: 0px;
    font-family: '{serif}';
    font-size: 18px;
}}
#symbolButton:hover {{ background-color: {t.raised}; border-color: {t.accent}; }}
#symbolButton:pressed {{ background-color: {t.accent_soft}; }}

"""


def _sidebar_and_file_tree_rules(t: Tokens, serif: str) -> str:
    """Rules for: sidebar and file tree."""
    return f"""/* ---- Sidebar and file tree ---- */
#sidebarFooter {{
    background-color: {t.chrome};
    border-top: 1px solid {t.border};
}}
#sidebarAction {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: {t.radius_small}px;
    padding: 7px 10px;
    text-align: left;
}}
#sidebarAction:hover {{ background-color: {t.raised}; }}
#sidebarAction:pressed {{ background-color: {t.raised_hover}; }}
#sidebarAction:focus {{ border-color: {t.accent}; }}

#sidebarHeader {{
    color: {t.title};
    font-family: '{serif}';
    font-size: 20px;
    font-weight: 600;
    padding: 10px 12px 4px 12px;
}}
QTreeView {{
    background-color: {t.chrome};
    border: none;
    outline: 0;
}}
QTreeView::item {{
    padding: 5px 4px;
    margin: 1px 6px 1px 2px;
    border-radius: {t.radius_small}px;
}}
QTreeView::item:hover:!selected {{ background-color: {t.raised}; }}
QTreeView::item:selected {{
    background-color: {t.select_bg};
    color: {t.select_fg};
}}

"""


def _settings_window_lists_rules(t: Tokens, serif: str) -> str:
    """Rules for: settings window lists."""
    return f"""/* ---- Settings window lists ---- */
QListWidget {{
    background-color: {t.chrome};
    border: none;
    border-right: 1px solid {t.border};
    outline: 0;
    padding: 8px 6px;
}}
QListWidget::item {{
    padding: 8px 12px;
    margin: 1px 0px;
    border-radius: {t.radius_small}px;
    color: {t.folder};
    font-family: '{serif}';
    font-size: 16px;
    font-weight: 600;
}}
QListWidget::item:hover:!selected {{ background-color: {t.raised}; }}
QListWidget::item:selected {{
    background-color: {t.select_bg};
    color: {t.select_fg};
}}

"""


def _read_only_text_rules() -> str:
    """Rules for: read-only text (markdown reference)."""
    return """/* ---- Read-only text (Markdown reference) ---- */
QTextBrowser { background-color: transparent; border: none; }

"""


def _inputs_rules(t: Tokens) -> str:
    """Rules for: inputs."""
    return f"""/* ---- Inputs ---- */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background-color: {t.panel};
    border: 1px solid {t.border};
    border-radius: {t.radius_small}px;
    padding: 5px 8px;
    selection-background-color: {t.accent};
    selection-color: {t.on_accent};
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {t.accent};
}}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled {{ color: {t.text_muted}; }}
QComboBox QAbstractItemView {{
    background-color: {t.panel};
    border: 1px solid {t.border};
    outline: 0;
    selection-background-color: {t.accent_soft};
    selection-color: {t.text_strong};
}}
QCheckBox, QRadioButton {{ spacing: 8px; background: transparent; }}
QCheckBox:disabled, QRadioButton:disabled {{ color: {t.text_muted}; }}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 16px;
    height: 16px;
    background-color: {t.canvas};
    border: 2px solid {t.text_muted};
    border-radius: {t.radius_small}px;
}}
QRadioButton::indicator {{ border-radius: 10px; }}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {t.accent}; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background-color: {t.accent};
    border-color: {t.accent};
}}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{
    background-color: {t.panel};
    border-color: {t.border};
}}
QGroupBox {{
    border: 1px solid {t.border};
    border-radius: {t.radius}px;
    margin-top: 12px;
    padding: 12px;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 4px; color: {t.text_muted}; }}

"""


def _menus_and_tooltips_rules(t: Tokens) -> str:
    """Rules for: menus and tooltips."""
    return f"""/* ---- Menus and tooltips ---- */
QMenu {{
    background-color: {t.panel};
    border: 1px solid {t.border};
    padding: 6px;
}}
QMenu::item {{ padding: 6px 24px 6px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background-color: {t.accent_soft}; color: {t.text_strong}; }}
QMenu::separator {{ height: 1px; background: {t.border}; margin: 6px 4px; }}
QToolTip {{
    background-color: {t.chrome};
    color: {t.text};
    border: 1px solid {t.border};
    border-radius: {t.radius_small}px;
    padding: 5px 10px;
}}

"""


def _empty_states_rules(t: Tokens, serif: str) -> str:
    """Rules for: empty states."""
    return f"""/* ---- Empty states ---- */
#emptyState {{
    background-color: {t.panel};
    border: 1px solid {t.border};
    border-radius: {t.radius}px;
}}
#emptyTitle {{
    color: {t.title};
    font-family: '{serif}';
    font-size: 20px;
    font-weight: 600;
    background: transparent;
}}
#emptyHint {{ color: {t.text_muted}; font-size: 13px; background: transparent; }}

"""


def _formula_popup_rules(t: Tokens) -> str:
    """Rules for: formula popup (the card under the cursor)."""
    return f"""/* ---- Formula popup (the card under the cursor) ---- */
#formulaPopup {{
    background-color: {t.panel};
    border: 1px solid {t.border};
    border-radius: {t.radius}px;
}}
#formulaPopup QLabel {{ background: transparent; color: {t.text}; }}

"""


def _status_bar_rules(t: Tokens, serif: str) -> str:
    """Rules for: status bar."""
    return f"""/* ---- Status bar ---- */
#statusToggle {{ padding: 2px 8px; }}
#editBadge {{ padding: 2px 8px; font-size: 12px; border: none; }}
#editBadge[consent="on"] {{ color: {t.success}; }}
#editBadge[consent="off"] {{ color: {t.text_muted}; }}
QStatusBar {{
    background-color: {t.chrome};
    border-top: 1px solid {t.border};
    color: {t.text_muted};
}}
QStatusBar::item {{ border: none; }}
QStatusBar QLabel {{ color: {t.text_muted}; font-size: 12px; padding: 2px 8px; }}
#statusPath {{ color: {t.text}; font-family: '{serif}'; font-size: 14px; }}

"""


def _scroll_bars_rules(t: Tokens) -> str:
    """Rules for: scroll bars: thin, no arrows."""
    return f"""/* ---- Scroll bars: thin, no arrows ---- */
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 0px; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 0px; }}
QScrollBar::handle:vertical {{
    background: {t.raised_hover};
    border-radius: 4px;
    min-height: 32px;
    margin: 2px 2px 2px 2px;
}}
QScrollBar::handle:horizontal {{
    background: {t.raised_hover};
    border-radius: 4px;
    min-width: 32px;
    margin: 2px 2px 2px 2px;
}}
QScrollBar::handle:hover {{ background: {t.text_muted}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
"""
