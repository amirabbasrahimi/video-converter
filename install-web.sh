#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON_BIN="$(printenv PYTHON_BIN || command -v python3)"
VENV_DIR="$PROJECT_DIR/.venv-web"
DATA_HOME="$(printenv XDG_DATA_HOME || printf '%s' "$HOME/.local/share")"
APP_DIR="$DATA_HOME/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
SYSTEM_PACKAGES="$(printenv VIDEO_CONVERTER_USE_SYSTEM_PACKAGES || printf '0')"

command -v "$PYTHON_BIN" >/dev/null || { echo "Python 3 executable '$PYTHON_BIN' was not found in PATH."; exit 1; }
"$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' || {
    echo "Python 3.10 or newer is required."
    exit 1
}
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || {
    echo "FFmpeg and FFprobe are required. Install them with: sudo apt install ffmpeg"
    exit 1
}

if [[ "$SYSTEM_PACKAGES" == "1" ]]; then
    "$PYTHON_BIN" -c 'import fastapi, uvicorn, multipart' || {
        echo "System web dependencies are missing. On Ubuntu run:"
        echo "  sudo apt install python3-fastapi python3-uvicorn python3-multipart"
        exit 1
    }
    "$PYTHON_BIN" -m venv --system-site-packages "$VENV_DIR"
    "$VENV_DIR/bin/python" -m pip install --no-deps --no-build-isolation -e "$PROJECT_DIR"
else
    "$PYTHON_BIN" -m venv "$VENV_DIR"
    "$VENV_DIR/bin/python" -m pip install -e "$PROJECT_DIR[web]"
fi

mkdir -p "$APP_DIR" "$ICON_DIR"
cp "$PROJECT_DIR/assets/video-converter.svg" "$ICON_DIR/video-converter.svg"
cat > "$APP_DIR/video-converter-web.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=VideoConverter Web
Comment=Open the local VideoConverter browser interface
Exec="$VENV_DIR/bin/video-converter-web"
Icon=video-converter
Path=$PROJECT_DIR
Terminal=true
Categories=AudioVideo;Video;Utility;
StartupNotify=true
DESKTOP
chmod 644 "$APP_DIR/video-converter-web.desktop"
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APP_DIR" || true
fi
echo "Installed. VideoConverter Web is available in the desktop application menu."
