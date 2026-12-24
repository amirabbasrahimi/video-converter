# VideoConverter

A cross-platform video compressor powered by FFmpeg. Version 0.4 adds configurable output formats, trimming, processing estimates and local diagnostics to the local Web interface, alongside the native desktop app.

## Features

- Web: convert FFmpeg-supported inputs to MP4, MKV, MOV, AVI or WebM (with VP9).
- Web: H.264, H.265/HEVC and VP9 encoding, with codec/container compatibility checks.
- Web: per-video visual trim editor with an in-browser player and independent start/end timeline handles, plus adjustable CRF quality, two-pass target-size mode and elapsed-time/ETA telemetry.
- Batch queue with per-file editable output names.
- Drag-and-drop video files and add all videos from a selected folder.
- Native OS file and folder dialogs, including system Places, bookmarks and mounted drives.
- Web: per-file and overall progress, output-size estimates, cancellation, local logs and exportable diagnostics.
- Collision-safe output names; source files are never overwritten.
- Local browser interface at http://127.0.0.1:8765, with a responsive queue, local folder browser and upload/conversion progress.
- Web service binds to loopback only; uploaded files are staged under the user's cache and removed after conversion.
- Desktop launcher integration on Linux.
- Windows installer and portable ZIP, plus Ubuntu 24.04 amd64 .deb, published on GitHub Releases.
- Headless Docker/CLI workflow for servers and automation.
- Optional Dockerized Web edition with explicit input/output mounts and loopback-only port publishing.

## Quick start — Linux desktop

Requirements: Python 3.10+, FFmpeg/FFprobe. Tkinter is no longer required.

~~~bash
sudo apt update
sudo apt install ffmpeg python3-venv
cd VideoConverter
./install-desktop.sh
~~~

After installation, launch **VideoConverter** from the desktop application menu. You can also run it from the project directory:

~~~bash
.venv/bin/python -m videoconverter
~~~

The native file picker provides the usual filesystem navigation, Places sidebar, mounted volumes and directory shortcuts. Use **Add folder** to queue supported video files from a chosen directory.

## Local web interface

The web edition runs a small FastAPI service on this computer and opens in your browser. It does not send files to a remote server and does not require an internet connection after its Python dependencies have been installed.

Requirements: Python 3.10+, FFmpeg/FFprobe and FastAPI, Uvicorn and python-multipart. The normal installer uses pip:
~~~bash
cd VideoConverter
./install-web.sh
~~~

If PyPI is unreachable on Ubuntu, use the distribution packages instead:
~~~bash
sudo apt install python3-fastapi python3-uvicorn python3-multipart
VIDEO_CONVERTER_USE_SYSTEM_PACKAGES=1 PYTHON_BIN=/usr/bin/python3 ./install-web.sh
~~~

Launch **VideoConverter Web** from the desktop application menu, or run:
~~~bash
./run-web.sh
~~~

The default address is http://127.0.0.1:8765. Keep the terminal window open while converting; press Ctrl+C there to stop the service. On Windows or macOS, install the web extra with python -m pip install -e ".[web]" and launch with python -m videoconverter --web. The web edition can also run without the desktop PySide6 dependency. You can choose videos with the browser file picker or drag them into the queue. Choose an existing writable output folder using **Browse folders**. In Docker mode, the picker is restricted to writable host folders mounted under `/output`; create subfolders inside `output/` before selecting them. The browser cannot directly expose arbitrary local filesystem paths, so the app provides a local folder browser restricted to your home directory and mounted data/media locations.

For a custom port:
~~~bash
./run-web.sh --port 8766
~~~

Security boundary: the web server refuses non-loopback bind addresses and checks Host/Origin headers. Do not put it behind a reverse proxy or expose it to your LAN. Uploaded source files are temporarily staged under ~/.cache/video-converter/web-jobs/ and deleted after the job ends; converted files remain in the selected output directory.

## Output names

The output filename is editable directly in the queue before conversion. The selected container extension is added automatically. If the field is empty, the app uses the original filename with the _compressed suffix. Existing output files are not overwritten; a numeric suffix is selected instead.

## Docker

Docker is optional and useful for reproducible headless conversion, automation, and an isolated Web service. The Web container currently limits uploads to 1 GiB per file and 1.5 GiB per queue to fit its bounded temporary storage. The normal desktop app remains native.

### Docker Web edition

~~~bash
mkdir -p input output logs
export VIDEO_UID="$(id -u)" VIDEO_GID="$(id -g)"
docker compose -f docker-compose.web.yml up --build -d
~~~

Open http://127.0.0.1:8765. Add videos through the browser or place them in input. Use **Trim** beside each queued video for player-based visual trimming. The Docker folder picker exposes writable mounted output locations (by default `/output`); converted files appear in `output/`, and persistent diagnostics are stored in `logs/`.

Stop with:

~~~bash
docker compose -f docker-compose.web.yml down
~~~

The Web container runs as non-root, drops Linux capabilities, uses a read-only root filesystem and temporary storage, and publishes only on host loopback. Do not expose it to a LAN or reverse proxy. The container cannot open the host file manager; use the mounted output folder on the host.

### Headless CLI

Docker is also intended for command-line and automation use. The normal desktop app does not require Docker or an X server.

~~~bash
mkdir -p input output
docker build -t video-converter:0.4.0 .
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$PWD/input:/input:ro" \
  -v "$PWD/output:/output" \
  video-converter:0.4.0 \
  --input /input/video.mkv --output-dir /output --codec h264 --quality 23
~~~

Batch input and custom output names:

~~~bash
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$PWD/input:/input:ro" -v "$PWD/output:/output" \
  video-converter:0.4.0 \
  --input /input/first.mkv --input /input/second.mov \
  --name first-final --name second-final --output-dir /output
~~~

Docker Compose is also provided in docker-compose.yml. Set UID and GID to your host user IDs if the output directory is not writable by the default numeric user.

## Downloads

The current test release is **v0.4.0-rc.3**: [Open the GitHub Release](https://github.com/amirabbasrahimi/video-converter/releases/tag/v0.4.0-rc.3). It contains the Windows installer, Windows portable ZIP, Ubuntu 24.04 amd64 Debian package and SHA256SUMS.

On Ubuntu 24.04 (amd64), install the Debian package with:

~~~bash
sudo apt install ./video-converter_0.4.0_amd64.deb
~~~

On Windows, run `VideoConverter-Setup-0.4.0.exe` or extract `VideoConverter-Portable-Windows-x64.zip` and launch `VideoConverter.exe`.

Windows packages include the Python runtime, PySide6 and FFmpeg/FFprobe binaries. Linux package bundles the application and declares FFmpeg and required system libraries as dependencies.

Download the matching file from the repository **Releases** page. Verify `SHA256SUMS` before installation. Windows builds must be produced on Windows; PyInstaller is not a cross-compiler.

The approved v0.4.0 feature scope is tracked in docs/ROADMAP_v0.4.0.md. Full installation and usage instructions are in [docs/INSTALLATION.md](docs/INSTALLATION.md).

## Quality notes

CRF is a quality target, not a target file size. Lower values retain more detail and produce larger files. A reasonable starting point is H.264 CRF 23 or H.265 CRF 28. Compare results before deleting originals. HDR, subtitles, chapters, attachments and unusual stream layouts are not guaranteed to be preserved exactly.

## Development

~~~bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[gui,web,build,test]"
python -m videoconverter
python -m unittest discover -s tests -v
ruff check .
~~~

## License

MIT. See LICENSE.
