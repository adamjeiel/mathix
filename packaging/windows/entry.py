# SPDX-License-Identifier: GPL-3.0-only
"""Starting point of the Windows program (PyInstaller runs this file as ``mathix.exe``)."""

from mathix.app import main

if __name__ == "__main__":
    raise SystemExit(main())
