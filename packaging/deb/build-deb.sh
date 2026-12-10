#!/usr/bin/env bash
# Builds mathix_<version>_<arch>.deb into dist/.
#
# Why the .deb carries its own libraries: Ubuntu 24.04 has no PySide6 package and ships
# matplotlib 3.6 (Mathix needs 3.8+), so the Python dependencies are installed into
# /opt/mathix/lib at build time. Only the system libraries Qt itself needs are declared
# as dependencies, and apt installs them for the user.
#
# Run it on the distribution you are targeting (the Python version is baked in), with
# internet access: ./packaging/deb/build-deb.sh
#
# Optional environment variables:
#   MATHIX_MAINTAINER   "Name <email>" written to the package (default below)
#   MATHIX_DEB_DEPS     Python packages to bundle ("" bundles only Mathix; used by tests)
#   MATHIX_WHEEL_FLAGS  extra flags for `pip wheel` (e.g. --no-build-isolation)
set -euo pipefail

cd "$(dirname "$0")/../.."
ROOT=$PWD

MAINTAINER=${MATHIX_MAINTAINER:-"Adam Jeiel <adamjeiel@users.noreply.github.com>"}
DEPS=${MATHIX_DEB_DEPS-"PySide6-Essentials matplotlib"}
WHEEL_FLAGS=${MATHIX_WHEEL_FLAGS-""}

VERSION=$(python3 -c 'import re, pathlib; print(re.search(r"__version__ = \"([^\"]+)\"", pathlib.Path("src/mathix/__init__.py").read_text()).group(1))')
ARCH=$(dpkg --print-architecture)
PY_MAJOR=$(python3 -c 'import sys; print(sys.version_info[0])')
PY_MINOR=$(python3 -c 'import sys; print(sys.version_info[1])')
PY_NEXT=$((PY_MINOR + 1))

WORK=$ROOT/dist/deb
PKG=$WORK/mathix_${VERSION}_${ARCH}
LIB=$PKG/opt/mathix/lib
DEB=$ROOT/dist/mathix_${VERSION}_${ARCH}.deb

echo ">> Building Mathix $VERSION for $ARCH (Python $PY_MAJOR.$PY_MINOR)"
rm -rf "$WORK" "$DEB"
mkdir -p "$WORK/wheel" "$LIB" "$PKG/DEBIAN" "$PKG/usr/bin" \
    "$PKG/usr/share/applications" "$PKG/usr/share/metainfo" "$PKG/usr/share/doc/mathix"

# 1. The Mathix wheel, then everything it needs, into one private folder.
# shellcheck disable=SC2086
python3 -m pip wheel . --no-deps $WHEEL_FLAGS -w "$WORK/wheel" -q
python3 -m pip install --target "$LIB" --no-deps --break-system-packages -q "$WORK"/wheel/mathix-*.whl
if [ -n "$DEPS" ]; then
    # shellcheck disable=SC2086
    python3 -m pip install --target "$LIB" --only-binary=:all: --break-system-packages -q $DEPS
fi
find "$LIB" -name '__pycache__' -prune -exec rm -rf {} +
find "$LIB" -name 'direct_url.json' -delete
rm -rf "$LIB/bin"  # pip's script wrappers point at this build folder

# 2. The command, the menu entry and the icons.
cat > "$PKG/usr/bin/mathix" <<'LAUNCHER'
#!/bin/sh
PYTHONPATH="/opt/mathix/lib${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m mathix "$@"
LAUNCHER
chmod 755 "$PKG/usr/bin/mathix"

PYTHONPATH=src python3 -c \
    'from mathix.platform.desktop_entry import render_desktop_entry; print(render_desktop_entry(["mathix"]), end="")' \
    > "$PKG/usr/share/applications/mathix.desktop"

cp packaging/appstream/io.github.adamjeiel.mathix.metainfo.xml "$PKG/usr/share/metainfo/"

for size in 32 64 128 256 512; do
    dest=$PKG/usr/share/icons/hicolor/${size}x${size}/apps
    mkdir -p "$dest"
    cp "src/mathix/ui/resources/icons/mathix-${size}.png" "$dest/mathix.png"
done

# 3. Documentation required by Debian policy.
cp LICENSE "$PKG/usr/share/doc/mathix/LICENSE"
cp CHANGELOG.md "$PKG/usr/share/doc/mathix/changelog"
gzip -9n "$PKG/usr/share/doc/mathix/changelog"
cat > "$PKG/usr/share/doc/mathix/copyright" <<COPYRIGHT
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: Mathix
Source: https://github.com/adamjeiel/mathix

Files: *
Copyright: Mathix contributors
License: GPL-3.0-only
 On Debian systems the full text is in /usr/share/common-licenses/GPL-3.
COPYRIGHT

# 4. Control file.
SIZE_KB=$(du -sk --exclude=DEBIAN "$PKG" | cut -f1)
cat > "$PKG/DEBIAN/control" <<CONTROL
Package: mathix
Version: $VERSION
Section: science
Priority: optional
Architecture: $ARCH
Maintainer: $MAINTAINER
Homepage: https://github.com/adamjeiel/mathix
Installed-Size: $SIZE_KB
Depends: python3 (>= $PY_MAJOR.$PY_MINOR), python3 (<< $PY_MAJOR.$PY_NEXT), libegl1, libgl1, libopengl0, libxkbcommon0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0, libxcb-render-util0, libxcb-shape0, libxcb-xinerama0, libdbus-1-3, libfontconfig1
Description: Offline Markdown notebook for studying math and engineering
 Mathix keeps your notes as plain Markdown files and previews LaTeX formulas
 in a popup next to the text cursor or the mouse pointer. It works offline and
 is available in English, Portuguese, Spanish and German.
CONTROL

# 5. Permissions and packaging.
chmod -R u+rwX,go+rX,go-w "$PKG"
(cd "$PKG" && find . -type f ! -path './DEBIAN/*' -print0 | sort -z | xargs -0 md5sum | sed 's|  \./|  |' > DEBIAN/md5sums)
dpkg-deb --root-owner-group --build "$PKG" "$DEB" >/dev/null
echo ">> Done: $DEB ($(du -h "$DEB" | cut -f1))"
