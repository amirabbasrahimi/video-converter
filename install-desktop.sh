#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="$PROJECT_DIR/.venv"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${HOME}/.local/share/icons/hicolor/scalable/apps"

command -v "$PYTHON_BIN" >/dev/null || { echo "Python 3 executable '$PYTHON_BIN' was not found in PATH."; exit 1; }
PYTHON_VERSION="$("$PYTHON_BIN" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
"$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' || {
    echo "Python 3.10 or newer is required (found $PYTHON_VERSION)."
    exit 1
}
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo "FFmpeg and FFprobe are required. Install them with: sudo apt install ffmpeg"; exit 1; }

"$PYTHON_BIN" -m venv "$VENV_DIR"
"$VENV_DIR/bin/python" -m pip install -e "$PROJECT_DIR[gui]"

mkdir -p "$APP_DIR" "$ICON_DIR"
cp "$PROJECT_DIR/assets/video-converter.svg" "$ICON_DIR/video-converter.svg"
cat > "$APP_DIR/video-converter.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=VideoConverter
Comment=Compress videos to MP4
Exec="$VENV_DIR/bin/python" -m videoconverter
Icon=video-converter
Path=$PROJECT_DIR
Terminal=false
Categories=AudioVideo;Video;Utility;
StartupNotify=true
EOF
chmod 644 "$APP_DIR/video-converter.desktop"
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APP_DIR" || true
fi
echo "Installed. VideoConverter is now available in the desktop application menu."
