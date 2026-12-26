# VideoConverter — Installation and Usage

[English](INSTALLATION.md) · [فارسی](INSTALLATION.fa.md)

VideoConverter has two application entry points: standalone desktop apps for Linux, Windows and macOS, and a separate local Web application. Desktop and Web use the same frontend assets and conversion API. Desktop uses an embedded Qt WebEngine view inside its own application window; it does not open an external browser. Docker is supported for the Web edition only.

## Downloads

Download the matching release asset from [GitHub Releases](https://github.com/amirabbasrahimi/video-converter/releases) and verify it using `SHA256SUMS` from the same release.

| Platform | Release asset | Architecture | Interface |
|---|---|---|---|
| Ubuntu 24.04 | `video-converter_<version>_amd64.deb` | x86_64 | Native Qt desktop |
| Windows installer | `VideoConverter-Setup-<version>.exe` | x64 | Native Qt desktop |
| Windows portable | `VideoConverter-Portable-Windows-x64.zip` | x64 | Native Qt desktop |
| macOS | `VideoConverter-macOS-arm64.dmg` / ZIP | Apple Silicon | Native Qt desktop |
| macOS | `VideoConverter-macOS-x86_64.dmg` / ZIP | Intel | Native Qt desktop |

The Linux DEB is architecture-specific because it contains a bundled PyInstaller/Qt runtime. It is currently built for Ubuntu 24.04 x86_64; do not install it on ARM64 or older distributions without a compatible build.

## Ubuntu 24.04 — Native desktop DEB

1. Download `video-converter_<version>_amd64.deb` from the release page.
2. Install it with APT:

```bash
sudo apt install ./video-converter_<version>_amd64.deb
```

3. Open **VideoConverter** from the desktop application menu, or run:

```bash
video-converter
```

This is a standalone desktop application. It opens its own window with the shared VideoConverter interface; it does not open an external browser. The app starts the shared FastAPI conversion API on a random loopback-only port and stops it when the window closes. The port is not fixed at 8765 and is not exposed to the LAN. The package bundles Python, Qt and Qt WebEngine. APT installs FFmpeg and the required Linux system libraries.

Remove it with:

```bash
sudo apt remove video-converter
```

## Windows — Native desktop installer

1. Install FFmpeg and FFprobe and ensure both executables are available on `PATH`.
2. Verify in PowerShell:

```powershell
ffmpeg -version
ffprobe -version
```

3. Run `VideoConverter-Setup-<version>.exe` and launch VideoConverter from the Start Menu or desktop shortcut.

The installer includes the native Qt application and Python runtime. It does not open a browser. The installer is currently unsigned, so Windows SmartScreen may show a publisher warning; verify SHA256 before running it.

## Windows — Native portable edition

1. Download `VideoConverter-Portable-Windows-x64.zip`.
2. Extract the complete `VideoConverter` folder to a location where you have write access.
3. Install FFmpeg/FFprobe and add them to `PATH`.
4. Run `VideoConverter.exe`.

The portable edition does not create an installation entry or require administrator access. Keep the extracted folder intact; do not move the executable out of its folder.

## macOS — Native desktop app

Choose the correct architecture:

- Apple Silicon (M1/M2/M3/M4): `VideoConverter-macOS-arm64.dmg` or ZIP.
- Intel: `VideoConverter-macOS-x86_64.dmg` or ZIP.

Install FFmpeg first:

```bash
brew install ffmpeg
```

Verify:

```bash
ffmpeg -version
ffprobe -version
```

Open the DMG and drag **VideoConverter.app** to Applications, or extract the ZIP and move the app bundle to Applications. Launch it from Finder or Launchpad. It opens a standalone Qt WebEngine window, does not launch an external browser, and starts the shared API only on a random loopback port.

macOS builds require macOS 14 Sonoma or newer (the bundled Qt runtime is built for macOS 14+). Builds are currently unsigned and not notarized. Gatekeeper may require Finder Control-click → **Open** on first launch. Do not remove quarantine attributes for software you do not trust.

## Local Web edition — source installation

This is a separate edition from the native desktop installers. Requirements: Python 3.10+, FFmpeg and FFprobe.

### Linux / Ubuntu

```bash
sudo apt update
sudo apt install -y ffmpeg python3 python3-venv
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
./install-web.sh
./run-web.sh
```

If PyPI is unavailable, install Ubuntu's packaged Web dependencies and use the system-package installer mode:

```bash
sudo apt install -y python3-fastapi python3-uvicorn python3-multipart python3-setuptools python3-wheel
VIDEO_CONVERTER_USE_SYSTEM_PACKAGES=1 PYTHON_BIN=/usr/bin/python3 ./install-web.sh
./run-web.sh
```

### Windows PowerShell

Install Python 3.10+ and FFmpeg/FFprobe, then:

```powershell
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[web]"
python run_web.py
```

### macOS

Install Python and FFmpeg, then:

```bash
brew install python ffmpeg
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[web]"
python run_web.py
```

Open http://127.0.0.1:8765. Keep the terminal open; press Ctrl+C to stop.

## Docker Web edition

Install Docker Engine and the Docker Compose plugin using the official instructions for your distribution. From the repository root:

```bash
mkdir -p input output logs
export VIDEO_UID="$(id -u)" VIDEO_GID="$(id -g)"
docker compose -f docker-compose.web.yml up --build -d
```

Open http://127.0.0.1:8765. The Docker file picker is intentionally restricted to writable mounted paths under `/output`. Input is read-only; output and logs are host-mounted. Stop with:

```bash
docker compose -f docker-compose.web.yml down
```

The container runs as non-root, uses a read-only root filesystem, drops Linux capabilities and publishes only on host loopback. Do not expose it to a LAN or the public Internet without a separate security design.

## Desktop and Web feature parity

The desktop window and Web edition load the same frontend files and call the same FastAPI conversion service. The queue, drag-and-drop, visual trim editor, MP4/MKV/MOV/AVI/WebM formats, H.264/H.265/VP9 options, quality and target-size modes, progress, ETA, folder browser and diagnostics are therefore shared. Docker remains a Web-only deployment and restricts file access to mounted paths.

## Web edition — compression and output

Recommended Web defaults are MP4, H.264, Medium preset and CRF 23. The displayed size estimate is a heuristic range, not a sample encode or a guarantee. Source complexity, resolution, frame rate, audio and input encoding affect the result. Target-size mode uses two-pass encoding; exact bytes are not guaranteed.

In non-Docker mode, the folder browser can navigate the local filesystem. The destination must already exist and be writable by the current user. Docker mode is restricted to mounted writable paths under `/output`.

## Troubleshooting

- FFmpeg not found: verify `ffmpeg -version` and `ffprobe -version` in the same environment used to launch the app.
- Linux GUI fails to start: launch `video-converter` from a terminal and inspect the Qt/PyInstaller error; confirm the APT-installed Qt system libraries are present.
- Windows portable app fails after moving: extract the complete ZIP again; keep all bundled files together.
- macOS app blocked: verify the checksum, then use Finder Control-click → Open. Builds are unsigned/not notarized.
- Web port 8765 busy: use `python run_web.py --port 8766`.
- Web output folder rejected: select an existing writable folder. Docker destinations must be mounted under `/output`.

## Security and privacy

The desktop edition embeds the Web UI in Qt WebEngine and starts the shared service on a random loopback-only port; the Web edition uses its configured loopback port. Both check Host/Origin headers. Do not expose it through a reverse proxy or LAN without authentication, authorization and TLS. Docker file access is restricted to explicit mounts. Logs contain operational diagnostics, not media contents.
