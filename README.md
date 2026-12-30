# VideoConverter — Free Open-Source Video Converter & Compressor

[English](README.md) · [فارسی](README.fa.md)

VideoConverter is a free, open-source, local-first video converter and compressor powered by FFmpeg. It provides one shared interface across Linux, Windows, macOS and the local Web edition. Desktop builds open a standalone application window with an embedded Qt WebEngine view; they do not launch an external browser. Your media stays on your computer.

## Choose your edition

| Edition | Download / deployment | Interface |
|---|---|---|
| Linux (Ubuntu 24.04 x86_64) | `.deb` installer | Standalone desktop application with the shared UI |
| Windows x64 | Setup `.exe` | Standalone desktop application with the shared UI |
| Windows x64 | Portable `.zip` | Standalone desktop application with the shared UI; no installation |
| macOS Apple Silicon / Intel | `.dmg` or `.zip` | Standalone desktop application with the shared UI |
| Local Web | Python source install | Browser at `127.0.0.1` |
| Docker Web | Docker Compose | Browser at `127.0.0.1`; mounted folders only |

**Important:** Desktop installers open a standalone app window and do not launch an external browser. They run the same frontend and local conversion API as the Web edition on an ephemeral loopback port. The Web edition remains a separate browser entry point.

## Features

### Desktop editions

- Same frontend, controls, dialogs and workflow as the Web edition, hosted in a standalone Qt desktop window.
- Add multiple videos, drag and drop files, or import a folder.
- Edit output filenames before conversion.
- Choose an output folder with the shared in-app directory browser.
- H.264, H.265/HEVC, VP9 and AV1 (SVT-AV1) encoding when supported by the installed FFmpeg build.
- Smart Quality mode: analyzes five representative lossless samples, searches for the smallest CRF that meets the selected SSIM threshold, validates the full output and re-encodes at higher quality if necessary.
- Manual CRF mode and two-pass target-size mode remain available. AV1 currently supports Smart Quality and manual CRF, not target-size mode.
- Preserves source bit depth and compatible pixel formats (including 10-bit) where the selected FFmpeg encoder supports them.
- Visual trimming, output-size guidance, editable output names and batch queue.
- Batch conversion queue, per-file progress, ETA, cancellation and diagnostics.
- Local FFmpeg processing; no media upload or cloud account.

### Local Web edition

- Visual per-video trimming with an in-browser video player and draggable in/out handles.
- MP4, MKV, MOV, AVI and WebM output with supported codec choices.
- Smart Quality reports both sample and full-video SSIM. SSIM is a structural similarity metric, not a perfect perceptual guarantee; the chosen profile controls the minimum target.
- Output-folder browser, elapsed time, progress, logs and exportable diagnostics.
- Runs locally; Docker mode restricts file access to explicitly mounted paths.

The desktop and Web editions share the same frontend assets and conversion API, so features and UI changes are delivered together instead of being reimplemented in separate interfaces.

See [Smart Compression engineering notes](docs/SMART_COMPRESSION.md) for the quality-analysis pipeline, codec trade-offs, benchmark limitations and known constraints.

## Downloads

Download installers and checksums from [GitHub Releases](https://github.com/amirabbasrahimi/video-converter/releases). See [installation and usage](docs/INSTALLATION.md).

## Quick start — Ubuntu DEB (desktop)

Download `video-converter_<version>_amd64.deb` from Releases, then:

```bash
sudo apt install ./video-converter_<version>_amd64.deb
```

Launch **VideoConverter** from the desktop application menu. The package includes Python, Qt WebEngine and the shared local application runtime; APT installs FFmpeg and required system libraries. The UI appears in its own application window; no external browser is opened.

## Quick start — Windows and macOS desktop

Download the matching desktop installer from GitHub Releases. macOS requires version 14 or newer. FFmpeg and FFprobe are currently separate prerequisites on Windows and macOS; see the installation guide.

## Quick start — Local Web from source

Requirements: Python 3.10+, FFmpeg and FFprobe.

```bash
sudo apt update
sudo apt install -y ffmpeg python3 python3-venv
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
./install-web.sh
./run-web.sh
```

Open http://127.0.0.1:8765.

## Quick start — Docker Web

```bash
mkdir -p input output logs
export VIDEO_UID="$(id -u)" VIDEO_GID="$(id -g)"
docker compose -f docker-compose.web.yml up --build -d
```

Open http://127.0.0.1:8765. Stop with:

```bash
docker compose -f docker-compose.web.yml down
```

Docker folder access is intentionally restricted to mounted paths. See [installation and usage](docs/INSTALLATION.md#docker-web-edition).

## Development

```bash
python -m pip install -e ".[desktop,web,test]" -r requirements-release.txt
ruff check .
python -m unittest discover -s tests -v
python -m compileall -q src tests run_gui.py run_web.py
```

Run the desktop GUI from source with `python run_gui.py`, or the Web edition with `python run_web.py`.

## Documentation

- [راهنمای نصب فارسی](docs/INSTALLATION.fa.md)
- [Installation and usage — English](docs/INSTALLATION.md)
- [Release notes](docs/RELEASE_NOTES_v0.5.2.md)
- [Competitive research and product roadmap](docs/COMPETITIVE_RESEARCH_2026-12-25.md)
- [Third-party notices](docs/THIRD_PARTY_NOTICES.md)
- [Security policy](SECURITY.md)
- [Contributing](CONTRIBUTING.md)

## License

VideoConverter application code is licensed under MIT. FFmpeg, Qt/PySide6 and other third-party components retain their respective licenses; see [third-party notices](docs/THIRD_PARTY_NOTICES.md).
