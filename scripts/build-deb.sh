#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
VERSION="${1:-$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"] )')}"
ARCH="all"
STAGE="$ROOT/build/deb-root"
OUTPUT="$ROOT/dist"

if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.+~][A-Za-z0-9.+~]+)?$ ]]; then
    echo "Invalid Debian package version: $VERSION" >&2
    exit 2
fi

rm -rf "$STAGE"
mkdir -p \
    "$STAGE/DEBIAN" \
    "$STAGE/usr/bin" \
    "$STAGE/usr/lib/python3/dist-packages" \
    "$STAGE/usr/share/applications" \
    "$STAGE/usr/share/icons/hicolor/scalable/apps" \
    "$STAGE/usr/share/doc/video-converter"
mkdir -p "$STAGE/usr/lib/python3/dist-packages/videoconverter/web"
install -m 644 "$ROOT/src/videoconverter/__init__.py" \
    "$STAGE/usr/lib/python3/dist-packages/videoconverter/__init__.py"
install -m 644 "$ROOT/src/videoconverter/core.py" \
    "$STAGE/usr/lib/python3/dist-packages/videoconverter/core.py"
cp -a "$ROOT/src/videoconverter/web/." \
    "$STAGE/usr/lib/python3/dist-packages/videoconverter/web/"
find "$STAGE" -type d -name __pycache__ -prune -exec rm -rf {} +
find "$STAGE" -type f -name '*.pyc' -delete
install -m 644 "$ROOT/assets/video-converter.svg" \
    "$STAGE/usr/share/icons/hicolor/scalable/apps/video-converter.svg"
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
install -m 644 "$ROOT/README.md" "$STAGE/usr/share/doc/video-converter/README.md"
install -m 644 "$ROOT/docs/THIRD_PARTY_NOTICES.md" \
    "$STAGE/usr/share/doc/video-converter/THIRD_PARTY_NOTICES.md"

cat > "$STAGE/usr/bin/video-converter" <<'WRAPPER'
#!/bin/sh
exec python3 -m videoconverter.web.app "$@"
WRAPPER
chmod 755 "$STAGE/usr/bin/video-converter"

cat > "$STAGE/usr/share/applications/video-converter.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=VideoConverter
Comment=Compress and trim videos locally in your browser
Exec=video-converter
Icon=video-converter
Terminal=true
Categories=AudioVideo;Video;Utility;
StartupNotify=true
DESKTOP
chmod 644 "$STAGE/usr/share/applications/video-converter.desktop"

cat > "$STAGE/DEBIAN/control" <<CONTROL
Package: video-converter
Version: $VERSION
Section: video
Priority: optional
Architecture: $ARCH
Maintainer: Amir Abbas Rahimi
Depends: ffmpeg, xdg-utils, python3 (>= 3.10), python3-fastapi, python3-uvicorn, python3-multipart
Installed-Size: $(du -sk "$STAGE/usr" | cut -f1)
Description: Local web-based video converter
 A local-only video converter with visual trimming, CRF quality controls,
 target-size encoding, output folder selection and diagnostic logs.
CONTROL

cat > "$STAGE/DEBIAN/postinst" <<'POSTINST'
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications || true
fi
exit 0
POSTINST
cat > "$STAGE/DEBIAN/postrm" <<'POSTRM'
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications || true
fi
exit 0
POSTRM
find "$STAGE" -type d -exec chmod 755 {} +
find "$STAGE" -type f -exec chmod 644 {} +
chmod 755 "$STAGE/usr/bin/video-converter" "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/postrm"

mkdir -p "$OUTPUT"
dpkg-deb --root-owner-group --build "$STAGE" \
    "$OUTPUT/video-converter_${VERSION}_${ARCH}.deb"
echo "Built: $OUTPUT/video-converter_${VERSION}_${ARCH}.deb"
