#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON_BIN="$(printenv PYTHON_BIN || command -v python3)"
VENV_DIR="$PROJECT_DIR/.venv-web"

command -v "$PYTHON_BIN" >/dev/null || { echo "Python 3 executable '$PYTHON_BIN' was not found in PATH."; exit 1; }
"$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' || {
    echo "Python 3.10 or newer is required."
    exit 1
}
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || {
    echo "FFmpeg and FFprobe are required. Install them with: sudo apt install ffmpeg"
    exit 1
}

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
    "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

"$VENV_DIR/bin/python" -m pip install --upgrade pip setuptools wheel
"$VENV_DIR/bin/python" -m pip install --upgrade -r "$PROJECT_DIR/requirements-runtime.txt"
"$VENV_DIR/bin/python" -m pip install --no-build-isolation --no-deps -e "$PROJECT_DIR"

cat <<EOF
Installed VideoConverter Web runtime with the same pinned API dependencies as Desktop.
Start it with: ./run-web.sh
Then open: http://127.0.0.1:8765
No extra desktop launcher is installed; Desktop and Web are separate entry points.
EOF
