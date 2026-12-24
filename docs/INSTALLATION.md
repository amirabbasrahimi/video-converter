# VideoConverter — Installation and Usage

Docker is optional. Choose native desktop, local Web, Docker Web, or headless CLI.

Current test release: [VideoConverter v0.4.0-rc.3](https://github.com/amirabbasrahimi/video-converter/releases/tag/v0.4.0-rc.3).

## Linux — Native Desktop

~~~bash
sudo apt update
sudo apt install -y ffmpeg python3 python3-venv
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
./install-desktop.sh
~~~

Launch VideoConverter from the desktop application menu or run .venv/bin/python -m videoconverter.

## Linux — Local Web

~~~bash
sudo apt update
sudo apt install -y ffmpeg python3 python3-venv
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
./install-web.sh
./run-web.sh
~~~

Open http://127.0.0.1:8765. Keep the terminal open; press Ctrl+C to stop. The service binds to loopback only. Add videos through the browser, select **Trim** beside a queued video to preview and set its visual in/out points, and choose an existing writable output folder. Open **Logs & Monitoring** to inspect and export browser, API and FFmpeg diagnostics.

If PyPI is unavailable on Ubuntu:

~~~bash
sudo apt install -y python3-fastapi python3-uvicorn python3-multipart python3-setuptools python3-wheel
VIDEO_CONVERTER_USE_SYSTEM_PACKAGES=1 PYTHON_BIN=/usr/bin/python3 ./install-web.sh
~~~

## Docker — Web edition

Install Docker Engine and the Docker Compose plugin using the official instructions for your distribution. From the repository root:

~~~bash
mkdir -p input output logs
export VIDEO_UID="$(id -u)" VIDEO_GID="$(id -g)"
docker compose -f docker-compose.web.yml up --build -d
~~~

Open http://127.0.0.1:8765. Add videos through the browser or put files in input; choose a writable folder under /output as destination. The folder browser intentionally exposes only writable mounted output locations in Docker. Results appear in the host output directory, and persistent diagnostics are stored in the host logs/ folder.

Stop:

~~~bash
docker compose -f docker-compose.web.yml down
~~~

The container runs as non-root, uses a read-only root filesystem, drops Linux capabilities, and is bound to host loopback. Do not expose it to a LAN or the public Internet. It cannot open the host file manager; open output on the host. Input is read-only and output is writable. Uploaded job staging is temporary.

## Docker — Headless CLI

~~~bash
docker build --target cli -t video-converter:0.4.0 .
mkdir -p input output
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$PWD/input:/input:ro" -v "$PWD/output:/output" \
  video-converter:0.4.0 --input /input/video.mkv --output-dir /output --codec h264 --quality 23
~~~

## Ubuntu 24.04 — Debian package (.deb)

Download `video-converter_0.4.0_amd64.deb` from GitHub Releases and install it with:

~~~bash
sudo apt install ./video-converter_0.4.0_amd64.deb
~~~

The package includes the native desktop application. FFmpeg and required Qt/system libraries are installed through declared package dependencies. Launch **VideoConverter** from the application menu or run `video-converter`.

To remove it:

~~~bash
sudo apt remove video-converter
~~~

## Windows — Installer and Portable

Windows packages are published on the GitHub Releases page. Download `VideoConverter-Setup-0.4.0.exe` for the installer, or extract `VideoConverter-Portable-Windows-x64.zip` and launch `VideoConverter.exe`.

The installer adds Start Menu shortcuts and optional desktop shortcuts. The portable ZIP does not require installation. Verify downloaded artifacts and review release notes before use.

## Usage

1. Add one or more videos using the file picker or drag-and-drop.
2. Edit the output filename if required and choose a writable output folder.
3. For each video, select **Trim** to open the visual editor. Preview the video, seek in the player, and drag the independent start/end timeline handles; apply the selected segment.
4. Select H.264 for broad compatibility or H.265/HEVC for potentially smaller files.
5. Choose an encoding preset. Slower presets generally trade time for compression efficiency.
6. Adjust CRF or choose target-size mode. Lower CRF retains more detail and usually produces larger files.
7. Start compression and monitor per-file progress and Logs & Monitoring.
8. Check the output before deleting the original.

CRF mode targets visual quality rather than an exact file size. Target-size mode reports feasibility and actual output size; exact byte-for-byte size cannot be guaranteed.

## Troubleshooting

- FFmpeg not found: install FFmpeg and verify ffmpeg -version and ffprobe -version.
- Port 8765 busy: use ./run-web.sh --port 8766 and open the matching localhost URL.
- Docker output not writable: check host permissions on output.
- Docker Web unavailable: inspect docker compose -f docker-compose.web.yml logs -f.
- Unsupported video: verify the installed FFmpeg build can decode the source.

## Security and privacy

Native Web binds to loopback and checks Host/Origin headers. Docker Web publishes 127.0.0.1:8765 only. Do not expose either service without separately reviewing authentication, authorization, TLS and threat model. Source videos are processed locally; Docker uploads are staged temporarily inside the local container.