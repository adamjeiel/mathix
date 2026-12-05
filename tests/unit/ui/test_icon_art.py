# SPDX-License-Identifier: GPL-3.0-only
"""The icon drawings are valid SVG and use the color they are given (no Qt needed)."""

from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET

from mathix.ui.resources.icon_art import ICON_NAMES, app_icon_svg, icon_svg

SVG_NS = "{http://www.w3.org/2000/svg}"


class TestIconArt(unittest.TestCase):
    def test_every_icon_is_well_formed_svg(self) -> None:
        for name in ICON_NAMES:
            root = ET.fromstring(icon_svg(name, "#ebdbb2"))
            self.assertEqual(root.tag, f"{SVG_NS}svg", name)
            self.assertGreater(len(list(root)), 0, f"{name} draws nothing")

    def test_color_is_applied(self) -> None:
        root = ET.fromstring(icon_svg("note", "#fabd2f"))
        self.assertEqual(root.get("stroke"), "#fabd2f")

    def test_the_icons_the_app_uses_exist(self) -> None:
        for name in ("library", "note", "settings", "symbols"):
            self.assertIn(name, ICON_NAMES)

    def test_unknown_icon_is_a_clear_error(self) -> None:
        with self.assertRaises(ValueError) as caught:
            icon_svg("nope", "#fff")
        self.assertIn("nope", str(caught.exception))

    def test_app_icon_is_well_formed(self) -> None:
        root = ET.fromstring(app_icon_svg("#fabd2f", "#282828"))
        self.assertEqual(root.tag, f"{SVG_NS}svg")
        self.assertEqual(len(list(root)), 2)


if __name__ == "__main__":
    unittest.main()
