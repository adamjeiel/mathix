# SPDX-License-Identifier: GPL-3.0-only
"""The app icon images ship with the package and are square PNGs (no Qt needed)."""

from __future__ import annotations

import struct
import unittest
from pathlib import Path

import mathix.ui.resources as resources_pkg

ICON_DIR = Path(resources_pkg.__file__).parent / "icons"
SIZES = (32, 64, 128, 256, 512)


def png_size(path: Path) -> tuple[int, int]:
    """Width and height from the PNG header."""
    header = path.read_bytes()[:24]
    assert header[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} is not a PNG"
    return struct.unpack(">II", header[16:24])


class TestAppIconFiles(unittest.TestCase):
    def test_all_sizes_exist_and_are_square(self) -> None:
        for size in SIZES:
            file = ICON_DIR / f"mathix-{size}.png"
            self.assertTrue(file.is_file(), file.name)
            self.assertEqual(png_size(file), (size, size), file.name)

    def test_icons_stay_small(self) -> None:
        for file in ICON_DIR.glob("*.png"):
            self.assertLess(file.stat().st_size, 600_000, file.name)

    def test_package_data_is_declared(self) -> None:
        pyproject = (Path(__file__).parents[3] / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("ui/resources/icons/*.png", pyproject)


if __name__ == "__main__":
    unittest.main()
