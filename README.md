# VideoConverter

A cross-platform, local-first video converter. The same Web interface runs on Ubuntu/Linux, Windows and macOS, with optional Docker deployment.

## Features

- Visual per-video trimming with an actual browser video player, seeking and draggable start/end timeline handles.
- MP4, MKV, MOV, AVI and WebM output with H.264, H.265/HEVC and VP9 compatibility checks.
- Recommended defaults: MP4, H.264, Medium preset and CRF 23.
- CRF-aware estimated output-size range that updates when files, trim points, codec, quality or preset change.
- Two-pass target-size mode.
- Batch queue, editable output names, collision-safe output paths and no source overwrite.
- Local filesystem output selection in native mode; explicit mounted output roots in Docker.
- Per-file and overall progress, elapsed time, ETA, logs and exportable diagnostics.
- Hover and keyboard-focus help for compression settings.
- Loopback-only local service; source videos are not sent to a remote server.

## Downloads

GitHub Releases provide:

- Ubuntu 24.04 .deb package.
- Windows x64 installer and portable ZIP.
- macOS DMG and ZIP for Apple Silicon and Intel.
- SHA256 checksums for all release assets.

See [Installation and usage](docs/INSTALLATION.md) and [GitHub Releases](https://github.com/amirabbasrahimi/video-converter/releases).

## Quick start — Ubuntu/Linux source install

Requirements: Python 3.10+, FFmpeg and FFprobe.

~~~bash
sudo apt update
sudo apt install -y ffmpeg python3 python3-venv
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
./install-web.sh
./run-web.sh
~~~

Open http://127.0.0.1:8765.

## Quick start — Docker Web

~~~bash
mkdir -p input output logs
export VIDEO_UID="$(id -u)" VIDEO_GID="$(id -g)"
docker compose -f docker-compose.web.yml up --build -d
~~~

Open http://127.0.0.1:8765. Stop with:

~~~bash
docker compose -f docker-compose.web.yml down
~~~

Docker output browsing is restricted to writable mounted paths under /output. Non-Docker local mode can browse the filesystem and select any existing directory writable by the current user.

## Windows and macOS

Download the matching installer from GitHub Releases. FFmpeg and FFprobe are separate prerequisites on these platforms:

- Windows: install FFmpeg and ensure both executables are on PATH.
- macOS Apple Silicon: `brew install ffmpeg`. Intel: install MacPorts and run `sudo port install ffmpeg`.

The macOS builds are currently unsigned and not notarized; use Finder Control-click → Open on first launch.

## Compression estimates

The size estimate is a heuristic range based on input file size, browser-readable duration, selected trim range, codec, CRF and preset. It is not a sample encode or a guarantee. Source complexity, resolution, frame rate, audio and input encoding can materially change the final size.

## Development

~~~bash
python -m pip install -e ".[gui,web,test]" ruff
ruff check .
python -m unittest discover -s tests -v
python -m compileall -q src tests run_web.py
~~~

The optional native PySide6 desktop GUI remains available from source via python -m videoconverter; the downloadable cross-platform release is the feature-complete local Web interface.

## Documentation

- [Installation and usage](docs/INSTALLATION.md)
- [Third-party notices](docs/THIRD_PARTY_NOTICES.md)
- [Release notes](docs/RELEASE_NOTES_v0.4.0.md)
- [Security policy](SECURITY.md)
- [Contributing](CONTRIBUTING.md)

## License

VideoConverter application code is licensed under MIT. FFmpeg and other third-party dependencies retain their respective licenses; see [Third-party notices](docs/THIRD_PARTY_NOTICES.md).
