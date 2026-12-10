# SPDX-License-Identifier: GPL-3.0-only
"""Design tokens and the generated style sheet (no Qt needed)."""

from __future__ import annotations

import re
import unittest

from mathix.ui.themes.stylesheet import build_stylesheet
from mathix.ui.themes.tokens import GRUVBOX_DARK_TOKENS as T

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_RGBA = re.compile(r"^rgba\(\s*\d+,\s*\d+,\s*\d+,\s*(0|1|0?\.\d+)\s*\)$")
# CSS features that Qt style sheets silently ignore; using them would be a lie.
_UNSUPPORTED = ("box-shadow", "transition", "gap:", "var(", "letter-spacing", "backdrop")


def _luminance(hex_color: str) -> float:
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(foreground: str, background: str) -> float:
    lighter, darker = sorted((_luminance(foreground), _luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


class TestTokens(unittest.TestCase):
    def test_every_color_is_valid(self) -> None:
        for name in (
            "chrome",
            "panel",
            "canvas",
            "raised",
            "raised_hover",
            "border",
            "text",
            "text_strong",
            "text_muted",
            "accent",
            "on_accent",
            "success",
            "danger",
        ):
            self.assertRegex(getattr(T, name), _HEX, name)
        self.assertRegex(T.accent_soft, _RGBA)

    def test_project_colors_are_kept(self) -> None:
        """The owner chose the page color and the text color."""
        self.assertEqual(T.canvas, "#3c3836")
        self.assertEqual(T.text, "#ebdbb2")

    def test_surfaces_get_lighter_step_by_step(self) -> None:
        order = [T.chrome, T.panel, T.canvas, T.raised, T.raised_hover]
        lums = [_luminance(c) for c in order]
        self.assertEqual(lums, sorted(lums))
        self.assertEqual(len(set(order)), len(order))

    def test_text_is_readable_on_every_surface_it_sits_on(self) -> None:
        for surface in (T.chrome, T.panel, T.canvas, T.raised):
            self.assertGreaterEqual(contrast(T.text, surface), 4.5, surface)
            self.assertGreaterEqual(contrast(T.text_strong, surface), 4.5, surface)
        for surface in (T.chrome, T.panel):  # muted text is only used on the darker surfaces
            self.assertGreaterEqual(contrast(T.text_muted, surface), 4.5, surface)

    def test_accent_buttons_are_readable(self) -> None:
        self.assertGreaterEqual(contrast(T.on_accent, T.accent), 4.5)
        self.assertGreaterEqual(contrast(T.on_accent, T.text_strong), 4.5)  # primary hover

    def test_status_colors_are_readable_on_the_status_bar(self) -> None:
        for color in (T.success, T.danger, T.accent):
            self.assertGreaterEqual(contrast(color, T.chrome), 4.5, color)

    def test_the_accent_is_visible_against_the_page(self) -> None:
        self.assertGreaterEqual(contrast(T.accent, T.canvas), 3.0)


class TestStyleSheet(unittest.TestCase):
    def setUp(self) -> None:
        self.qss = build_stylesheet(T)

    def test_braces_are_balanced_and_nothing_is_left_unfilled(self) -> None:
        self.assertEqual(self.qss.count("{"), self.qss.count("}"))
        self.assertNotIn("{t.", self.qss)
        self.assertNotIn("None", self.qss)

    def test_every_rule_has_well_formed_declarations(self) -> None:
        text = re.sub(r"/\*.*?\*/", "", self.qss, flags=re.S)
        blocks = re.findall(r"([^{}]+)\{([^{}]*)\}", text)
        self.assertGreater(len(blocks), 30)
        for selector, body in blocks:
            self.assertTrue(selector.strip(), "empty selector")
            for declaration in filter(None, (d.strip() for d in body.split(";"))):
                self.assertRegex(
                    declaration, r"^[a-z-]+\s*:\s*\S.*$", f"{selector!r}: {declaration}"
                )

    def test_only_token_colors_are_used(self) -> None:
        allowed = {
            getattr(T, name).lower()
            for name in (
                "chrome",
                "panel",
                "canvas",
                "raised",
                "raised_hover",
                "border",
                "text",
                "text_strong",
                "text_muted",
                "accent",
                "on_accent",
                "title",
                "folder",
                "select_fg",
                "success",
                "danger",
            )
        }
        allowed.add(T.select_bg.lower())  # a hex color in the light theme, rgba in the dark one
        for color in re.findall(r"#[0-9a-fA-F]{6}\b", self.qss):
            self.assertIn(color.lower(), allowed)

    def test_no_css_that_qt_ignores(self) -> None:
        for word in _UNSUPPORTED:
            self.assertNotIn(word, self.qss)

    def test_widgets_the_app_relies_on_are_styled(self) -> None:
        for selector in (
            "#sidebarFooter",
            "#sidebarAction",
            "#statusToggle",
            "#mathPanel",
            "#symbolButton",
            "#panelTitle",
            "#sidebarHeader",
            "QPushButton",
            "QTextBrowser",
            "QToolButton",
            "QTreeView::item:selected",
            "QStatusBar",
            "QScrollBar",
            "QMenu",
            "QToolTip",
            "QLineEdit",
            "QListWidget::item",
        ):
            self.assertIn(selector, self.qss)

    def test_the_editor_is_left_alone(self) -> None:
        """The Markdown editor styles itself (editor/palette.py)."""
        self.assertNotIn("QPlainTextEdit", self.qss)


if __name__ == "__main__":
    unittest.main()
