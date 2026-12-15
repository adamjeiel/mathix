# SPDX-License-Identifier: GPL-3.0-only
"""Make ``mathix.ico`` (the Windows icon) from the PNG icons shipped with the package.

Run by ``build.ps1`` before PyInstaller. Needs Pillow, which matplotlib already installs.
"""

from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ICONS = HERE.parents[1] / "src" / "mathix" / "ui" / "resources" / "icons"
SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]

with Image.open(ICONS / "mathix-256.png") as image:
    image.convert("RGBA").save(HERE / "mathix.ico", format="ICO", sizes=SIZES)
