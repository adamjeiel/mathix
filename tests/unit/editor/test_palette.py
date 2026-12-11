# SPDX-License-Identifier: GPL-3.0-only
"""The editor colors must be readable (WCAG contrast), not just pretty."""

from __future__ import annotations

import unittest

from mathix.editor.palette import GRUVBOX_DARK


def _luminance(hex_color: str) -> float:
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(foreground: str, background: str) -> float:
    """WCAG contrast ratio: 1 (invisible) to 21 (black on white)."""
    lighter, darker = sorted((_luminance(foreground), _luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


class TestGruvboxDarkContrast(unittest.TestCase):
    def test_project_colors(self) -> None:
        self.assertEqual(GRUVBOX_DARK.background, "#3c3836")
        self.assertEqual(GRUVBOX_DARK.text, "#ebdbb2")

    def test_text_colors_are_readable(self) -> None:
        p = GRUVBOX_DARK
        for name in (
            "text",
            "heading",
            "bold",
            "italic",
            "link",
            "external_link",
            "image",
            "list_marker",
        ):
            with self.subTest(color=name):
                self.assertGreaterEqual(contrast(getattr(p, name), p.background), 4.5)

    def test_secondary_colors_are_still_visible(self) -> None:
        p = GRUVBOX_DARK
        for name in ("marker", "quote", "line_numbers"):
            with self.subTest(color=name):
                self.assertGreaterEqual(contrast(getattr(p, name), p.background), 3.0)

    def test_highlight_backgrounds_keep_text_readable(self) -> None:
        p = GRUVBOX_DARK
        self.assertGreaterEqual(contrast(p.math, p.math_bg), 4.5)
        self.assertGreaterEqual(contrast(p.code, p.code_bg), 4.5)

    def test_grid_is_a_faint_texture(self) -> None:
        p = GRUVBOX_DARK
        # Visible enough to be a grid, but far below text contrast.
        ratio = contrast(p.grid, p.background)
        self.assertGreater(ratio, 1.02)
        self.assertLess(ratio, 1.25)


if __name__ == "__main__":
    unittest.main()
