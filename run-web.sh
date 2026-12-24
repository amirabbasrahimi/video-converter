#!/usr/bin/env bash
set -euo pipefail
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [[ ! -x "$PROJECT_DIR/.venv-web/bin/video-converter-web" ]]; then
    echo "Web dependencies are not installed. Run ./install-web.sh first."
    exit 1
fi
exec "$PROJECT_DIR/.venv-web/bin/video-converter-web" "$@"
