#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
VERSION="${1:-$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')}"
ARCH="${DEB_ARCH:-amd64}"
STAGE="$ROOT/build/deb-root"
OUTPUT="$ROOT/dist"
if [[ "$ARCH" != "amd64" ]]; then echo "Only amd64 is currently supported." >&2; exit 2; fi
if [[ ! -x "$ROOT/dist/VideoConverter/VideoConverter" ]]; then echo "PyInstaller output missing." >&2; exit 2; fi
rm -rf "$STAGE"
mkdir -p "$STAGE/DEBIAN" "$STAGE/opt/video-converter" "$STAGE/usr/bin" "$STAGE/usr/share/applications" "$STAGE/usr/share/icons/hicolor/scalable/apps" "$STAGE/usr/share/doc/video-converter" "$OUTPUT"
cp -a "$ROOT/dist/VideoConverter/." "$STAGE/opt/video-converter/"
cat > "$STAGE/usr/bin/video-converter" <<'WRAPPER'
#!/bin/sh
exec /opt/video-converter/VideoConverter "$@"
WRAPPER
chmod 755 "$STAGE/usr/bin/video-converter"
install -m 644 "$ROOT/assets/video-converter.svg" "$STAGE/usr/share/icons/hicolor/scalable/apps/video-converter.svg"
install -m 644 "$ROOT/LICENSE" "$STAGE/opt/video-converter/LICENSE"
install -m 644 "$ROOT/README.md" "$STAGE/usr/share/doc/video-converter/README"
install -m 644 "$ROOT/LICENSE" "$STAGE/usr/share/doc/video-converter/copyright"
cat > "$STAGE/usr/share/doc/video-converter/copyright" <<'COPYRIGHT'
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: VideoConverter
Source: https://github.com/amirabbasrahimi/video-converter

Files: *
Copyright: 2026 Amir Abbas Rahimi
License: MIT
 Permission is hereby granted, free of charge, to any person obtaining a copy
 of this software and associated documentation files (the "Software"), to deal
 in the Software without restriction, including without limitation the rights
 to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 copies of the Software, and to permit persons to whom the Software is
 furnished to do so, subject to the following conditions:
 .
 The above copyright notice and this permission notice shall be included in all
 copies or substantial portions of the Software.
 .
 THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
COPYRIGHT
cat > "$STAGE/usr/share/applications/video-converter.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=VideoConverter
Comment=Compress videos locally with FFmpeg
Exec=video-converter
Icon=video-converter
Terminal=false
Categories=AudioVideo;Video;Utility;
StartupNotify=true
DESKTOP
INSTALLED_SIZE="$(du -sk "$STAGE/opt/video-converter" | cut -f1)"
cat > "$STAGE/DEBIAN/control" <<CONTROL
Package: video-converter
Version: $VERSION
Section: video
Priority: optional
Architecture: $ARCH
Maintainer: Amir Abbas Rahimi
Depends: ffmpeg, libegl1, libgl1, libx11-xcb1, libxkbcommon0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0, libxcb-render-util0, libxcb-shape0, libxcb-xinerama0, libxcb-xkb1
Installed-Size: $INSTALLED_SIZE
Description: Local desktop video converter powered by FFmpeg
 Compress and convert videos locally with H.264 and H.265 encoding.
CONTROL
cat > "$STAGE/DEBIAN/postinst" <<'POSTINST'
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then update-desktop-database -q || true; fi
exit 0
POSTINST
cat > "$STAGE/DEBIAN/postrm" <<'POSTRM'
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then update-desktop-database -q || true; fi
exit 0
POSTRM
chmod 755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/postrm"
dpkg-deb --root-owner-group --build "$STAGE" "$OUTPUT/video-converter_${VERSION}_${ARCH}.deb"
echo "Built: $OUTPUT/video-converter_${VERSION}_${ARCH}.deb"