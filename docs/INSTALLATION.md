# VideoConverter — Installation and Usage

Docker is optional. Choose native desktop, local Web, Docker Web, or headless CLI.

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
sudo apt install -y ffmpeg python3
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
./install-web.sh
./run-web.sh
~~~

Open http://127.0.0.1:8765. Keep the terminal open; press Ctrl+C to stop. The service binds to loopback only. Add videos through the browser and select an existing output folder.

If PyPI is unavailable on Ubuntu:

~~~bash
sudo apt install -y python3-fastapi python3-uvicorn python3-multipart
VIDEO_CONVERTER_USE_SYSTEM_PACKAGES=1 PYTHON_BIN=/usr/bin/python3 ./install-web.sh
~~~

## Docker — Web edition

Install Docker Engine and the Docker Compose plugin using the official instructions for your distribution. From the repository root:

~~~bash
mkdir -p input output
export VIDEO_UID="$(id -u)" VIDEO_GID="$(id -g)"
docker compose -f docker-compose.web.yml up --build -d
~~~

Open http://127.0.0.1:8765. Add videos through the browser or put files in input; choose /output as destination. Results appear in the host output directory.

Stop:

~~~bash
docker compose -f docker-compose.web.yml down
~~~

The container runs as non-root, uses a read-only root filesystem, drops Linux capabilities, and is bound to host loopback. Do not expose it to a LAN or the public Internet. It cannot open the host file manager; open output on the host. Input is read-only and output is writable. Uploaded job staging is temporary.

## Docker — Headless CLI

~~~bash
docker build --target cli -t video-converter:0.3.0-dev .
mkdir -p input output
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$PWD/input:/input:ro" -v "$PWD/output:/output" \
  video-converter:0.3.0-dev --input /input/video.mkv --output-dir /output --codec h264 --quality 23
~~~

## Windows — Installer and Portable

Windows packages are built by the Windows packages GitHub Actions workflow. Until a public release exists:

1. Open the repository on GitHub.
2. Select Actions → Windows packages.
3. Open the latest successful run.
4. Download the VideoConverter-Windows-x64 artifact.
5. Extract it. Run the Setup EXE to install, or extract the Portable ZIP and launch VideoConverter.exe.

The installer adds Start Menu shortcuts and optional desktop shortcuts. The portable ZIP does not require installation. Verify downloaded artifacts and review release notes before use.

## Usage

1. Add one or more videos using the file picker or drag-and-drop.
2. Edit the output filename if required and choose the output folder.
3. Select H.264 for broad compatibility or H.265/HEVC for potentially smaller files.
4. Choose an encoding preset. Slower presets generally trade time for compression efficiency.
5. Adjust CRF. Lower values retain more detail and usually produce larger files; higher values reduce size and quality.
6. Start compression and monitor per-file progress.
7. Check the output before deleting the original.

Current v0.3 behavior: output is MP4. CRF controls quality, not an exact output size. Advanced output format, trim, target size and monitoring are planned for v0.4.0.

## Troubleshooting

- FFmpeg not found: install FFmpeg and verify ffmpeg -version and ffprobe -version.
- Port 8765 busy: use ./run-web.sh --port 8766 and open the matching localhost URL.
- Docker output not writable: check host permissions on output.
- Docker Web unavailable: inspect docker compose -f docker-compose.web.yml logs -f.
- Unsupported video: verify the installed FFmpeg build can decode the source.

## Security and privacy

Native Web binds to loopback and checks Host/Origin headers. Docker Web publishes 127.0.0.1:8765 only. Do not expose either service without separately reviewing authentication, authorization, TLS and threat model. Source videos are processed locally; Docker uploads are staged temporarily inside the local container.