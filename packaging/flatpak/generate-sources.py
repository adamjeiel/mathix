#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Write ``python-deps.json``: the offline list of Python packages for the Flatpak build.

Flathub builds without internet, so every package must be a fixed download with a checksum.
This script asks pip which wheels matplotlib needs (for Python 3.12, the version inside the
Flatpak runtime), reads their address and SHA-256 from PyPI, and writes the module that the
recipe includes. Run it again when you change dependencies:

    python3 packaging/flatpak/generate-sources.py

It needs internet and pip. Re-run with a different PYTHON_VERSION if the runtime changes.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

PYTHON_VERSION = "3.12"  # the Python inside org.kde.Platform 6.8
REQUIREMENTS = ["matplotlib"]  # PySide6 comes from the base app, not from here
ARCHES = {"x86_64": "x86_64", "aarch64": "aarch64"}  # Flatpak arch -> wheel platform tag
OUT = Path(__file__).with_name("python-deps.json")


def wheel_names(arch: str) -> list[str]:
    """File names of the wheels pip would install for this CPU."""
    tag = ARCHES[arch]
    platforms = [f"manylinux_2_28_{tag}", f"manylinux_2_17_{tag}", f"manylinux2014_{tag}"]
    with tempfile.TemporaryDirectory() as tmp:
        command = [sys.executable, "-m", "pip", "download", "--only-binary=:all:", "-q", "-d", tmp]
        command += ["--python-version", PYTHON_VERSION, "--implementation", "cp"]
        command += ["--abi", f"cp{PYTHON_VERSION.replace('.', '')}"]
        for platform in platforms:
            command += ["--platform", platform]
        subprocess.run([*command, *REQUIREMENTS], check=True)
        return sorted(path.name for path in Path(tmp).iterdir())


def pypi_source(filename: str) -> dict[str, str]:
    """The download address and SHA-256 PyPI lists for one wheel."""
    project, version = filename.split("-")[:2]
    with urllib.request.urlopen(f"https://pypi.org/pypi/{project}/{version}/json") as reply:
        files = json.load(reply)["urls"]
    for entry in files:
        if entry["filename"] == filename:
            return {"type": "file", "url": entry["url"], "sha256": entry["digests"]["sha256"]}
    raise SystemExit(f"PyPI does not list {filename}")


def main() -> None:
    sources: list[dict[str, object]] = []
    seen: dict[str, dict[str, object]] = {}
    for arch in ARCHES:
        for name in wheel_names(arch):
            source = pypi_source(name)
            entry = seen.setdefault(name, {**source, "only-arches": []})
            entry["only-arches"].append(arch)  # type: ignore[attr-defined]
    for entry in seen.values():
        if set(entry["only-arches"]) == set(ARCHES):  # type: ignore[call-overload]
            del entry["only-arches"]  # the same file for every CPU (pure Python)
        sources.append(entry)
    module = {
        "name": "python-deps",
        "buildsystem": "simple",
        "build-commands": [
            "pip3 install --prefix=/app --no-index --no-deps --find-links=file://${PWD} *.whl"
        ],
        "sources": sources,
    }
    OUT.write_text(json.dumps(module, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.name}: {len(sources)} files")  # noqa: T201


if __name__ == "__main__":
    main()
