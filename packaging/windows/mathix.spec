# SPDX-License-Identifier: GPL-3.0-only
# PyInstaller recipe for the Windows program. Run it through build.ps1, not by hand.
# One folder (not one file): it starts faster and antivirus programs trust it more.
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

HERE = Path(SPECPATH)  # noqa: F821 - SPECPATH is provided by PyInstaller

# The icons, the language files and the fonts live inside the package as data files.
datas = collect_data_files("mathix")

# The formula renderer imports these by name at run time, so PyInstaller cannot see them.
hiddenimports = [
    "matplotlib.backends.backend_agg",
    "matplotlib.figure",
    "matplotlib.font_manager",
    "matplotlib.lines",
]

analysis = Analysis(  # noqa: F821
    [str(HERE / "entry.py")],
    pathex=[],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "pytest"],
)
archive = PYZ(analysis.pure)  # noqa: F821
program = EXE(  # noqa: F821
    archive,
    analysis.scripts,
    exclude_binaries=True,
    name="mathix",
    icon=str(HERE / "mathix.ico"),
    console=False,  # a window program: no black terminal behind it
)
COLLECT(  # noqa: F821
    program,
    analysis.binaries,
    analysis.datas,
    name="Mathix",
)
