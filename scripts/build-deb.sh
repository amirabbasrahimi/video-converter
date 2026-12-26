#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
VERSION="${1:-$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')}"
BUNDLE="${2:-$ROOT/dist/VideoConverter}"
ARCH="amd64"
STAGE="$ROOT/build/deb-root"
OUTPUT="$ROOT/dist"

if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.+~][A-Za-z0-9.+~]+)?$ ]]; then
    echo "Invalid Debian package version: $VERSION" >&2
    exit 2
fi
if [[ ! -x "$BUNDLE/VideoConverter" ]]; then
    echo "Native PyInstaller bundle not found: $BUNDLE/VideoConverter" >&2
    echo "Build it first with PyInstaller using run_gui.py (not run_web.py)." >&2
    exit 2
fi
if [[ ! -s "$BUNDLE/_internal/videoconverter/web/static/index.html" ]]; then
    echo "Shared Web frontend assets are missing from the desktop bundle." >&2
    exit 2
fi
WEBENGINE_PROCESS="$(find "$BUNDLE" -type f -name QtWebEngineProcess -perm /111 -print -quit)"
if [[ -z "$WEBENGINE_PROCESS" ]]; then
    echo "Executable QtWebEngineProcess helper is missing from the desktop bundle." >&2
    exit 2
fi

rm -rf "$STAGE"
mkdir -p \
    "$STAGE/DEBIAN" \
    "$STAGE/opt/video-converter" \
    "$STAGE/usr/bin" \
    "$STAGE/usr/share/applications" \
    "$STAGE/usr/share/icons/hicolor/scalable/apps" \
    "$STAGE/usr/share/doc/video-converter"
cp -a "$BUNDLE/." "$STAGE/opt/video-converter/"
install -m 644 "$ROOT/assets/video-converter.svg" \
    "$STAGE/usr/share/icons/hicolor/scalable/apps/video-converter.svg"
install -m 644 "$ROOT/LICENSE" "$STAGE/usr/share/doc/video-converter/copyright"
install -m 644 "$ROOT/README.md" "$STAGE/usr/share/doc/video-converter/README.md"
install -m 644 "$ROOT/docs/THIRD_PARTY_NOTICES.md" \
    "$STAGE/usr/share/doc/video-converter/THIRD_PARTY_NOTICES.md"

cat > "$STAGE/usr/bin/video-converter" <<'WRAPPER'
#!/bin/sh
set -eu
exec /opt/video-converter/VideoConverter "$@"
WRAPPER
chmod 755 "$STAGE/usr/bin/video-converter"

cat > "$STAGE/usr/share/applications/video-converter.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=VideoConverter
GenericName=Video Converter
Comment=Compress and convert videos with a native desktop application
Exec=video-converter
Icon=video-converter
Terminal=false
Categories=AudioVideo;Video;Utility;
StartupNotify=true
StartupWMClass=VideoConverter
DESKTOP
chmod 644 "$STAGE/usr/share/applications/video-converter.desktop"

cat > "$STAGE/DEBIAN/control" <<CONTROL
Package: video-converter
Version: $VERSION
Section: video
Priority: optional
Architecture: $ARCH
Maintainer: Amir Abbas Rahimi
Depends: ffmpeg, xdg-utils, libgl1, libegl1, libx11-6, libxext6, libxrender1, libxi6, libsm6, libice6, libdbus-1-3, libfontconfig1, libglib2.0-0, libstdc++6, libgcc-s1, zlib1g, libxcb1, libxcb-glx0, libxcb-shm0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0, libxcb-render-util0, libxcb-shape0, libxcb-xinerama0, libxcb-xkb1, libxcb-util1, libxkbcommon0, libxkbcommon-x11-0, libnss3, libgbm1, libasound2t64, libatk1.0-0t64, libatk-bridge2.0-0t64, libcups2t64, libdrm2, libxcomposite1, libxdamage1, libxfixes3, libxrandr2, libpango-1.0-0, libcairo2, libgtk-3-0t64, libatspi2.0-0t64, libxshmfence1, libwayland-client0, libwayland-cursor0, libwayland-egl1
Installed-Size: $(du -sk "$STAGE/opt" "$STAGE/usr" | awk '{sum += $1} END {print sum}')
Description: Desktop video converter and compressor with shared Web UI
 VideoConverter is a local-first desktop application powered by FFmpeg.
 It runs in its own Qt window and uses an embedded, loopback-only local API.
 It does not launch an external browser or expose the service to the LAN.
CONTROL

find "$STAGE" -type d -exec chmod 755 {} +
find "$STAGE" -type f ! -path "$STAGE/opt/video-converter/*" -exec chmod 644 {} +
chmod 755 "$STAGE/usr/bin/video-converter" "$STAGE/opt/video-converter/VideoConverter"
# Preserve executable bits for QtWebEngineProcess and any other bundled runtime helpers.
mkdir -p "$OUTPUT"
rm -f "$OUTPUT/video-converter_${VERSION}_${ARCH}.deb"
dpkg-deb --root-owner-group --build "$STAGE" \
    "$OUTPUT/video-converter_${VERSION}_${ARCH}.deb"
echo "Built native desktop package: $OUTPUT/video-converter_${VERSION}_${ARCH}.deb"
