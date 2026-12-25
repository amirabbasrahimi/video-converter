# VideoConverter — Installation and Usage

VideoConverter 0.4.0 uses one local Web interface on Linux, Windows and macOS. The server binds to loopback only; the browser is the user interface. Docker is optional.

## Downloads

Download the matching asset and verify it against SHA256SUMS from the same GitHub Release:

| Platform | Release asset | Architecture |
|---|---|---|
| Ubuntu 24.04 | video-converter_0.4.0_all.deb | Python package; host FFmpeg architecture |
| Windows | VideoConverter-Setup-0.4.0.exe | x64 |
| Windows portable | VideoConverter-Portable-Windows-x64.zip | x64 |
| macOS | VideoConverter-macOS-arm64.dmg / ZIP | Apple Silicon |
| macOS | VideoConverter-macOS-x86_64.dmg / ZIP | Intel |

The Debian package targets Ubuntu 24.04. Windows assets are x64. macOS assets are built on macOS 15 runners; earlier macOS versions have not yet been validated.

## Ubuntu 24.04 — Debian package

The package installs the local Web application, a desktop-menu launcher, and its Python dependencies. APT installs FFmpeg automatically.

~~~bash
sudo apt update
sudo apt install ./video-converter_0.4.0_all.deb
~~~

Launch **VideoConverter** from the application menu, or run:

~~~bash
video-converter
~~~

The launcher opens the browser at http://127.0.0.1:8765. Keep its terminal open while using the app; press Ctrl+C to stop the server.

To remove:

~~~bash
sudo apt remove video-converter
~~~

## Windows — Installer

1. Install FFmpeg and FFprobe from the official FFmpeg download page or a trusted Windows package provider.
2. Ensure both ffmpeg.exe and ffprobe.exe are available in the system PATH.
3. Verify in PowerShell:

~~~powershell
ffmpeg -version
ffprobe -version
~~~

4. Run VideoConverter-Setup-0.4.0.exe and launch VideoConverter from the Start Menu.

The Windows installer is currently unsigned, so SmartScreen may display a publisher warning. Verify the download checksum before continuing. The launcher opens a console window for the local server and opens the browser. Keep the console window open while converting; press Ctrl+C there to stop the server. The portable ZIP contains the same application folder and does not install a Start Menu entry. Extract it and run VideoConverter.exe.

## macOS — DMG or ZIP

Choose the asset matching the Mac's processor:

- Apple Silicon (M1/M2/M3/M4): VideoConverter-macOS-arm64.dmg
- Intel: VideoConverter-macOS-x86_64.dmg

Install the FFmpeg prerequisite first:

**Apple Silicon:** Homebrew

~~~bash
brew install ffmpeg
~~~

**Intel:** MacPorts (recommended for current Intel macOS releases)

Install MacPorts from [macports.org/install.php](https://www.macports.org/install.php), then run:

~~~bash
sudo port selfupdate
sudo port install ffmpeg
~~~

The app searches Homebrew and MacPorts locations automatically. Verify both tools:

~~~bash
ffmpeg -version
ffprobe -version
~~~

Open the DMG and drag **VideoConverter.app** to Applications. The ZIP contains the same app bundle.

These builds are currently unsigned and not notarized. On first launch, use Finder's Control-click → **Open**, then confirm the macOS warning. The app opens the browser and runs the local server as a background app; quit VideoConverter from the Dock or Activity Monitor when finished. Do not remove quarantine attributes for software you do not trust.

## Local Web — Install from source (no Docker)

Requirements: Python 3.10+, FFmpeg and FFprobe.

### Linux

~~~bash
sudo apt update
sudo apt install -y ffmpeg python3 python3-venv
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
./install-web.sh
./run-web.sh
~~~

If PyPI is unavailable on Ubuntu, install the distribution packages:

~~~bash
sudo apt install -y python3-fastapi python3-uvicorn python3-multipart python3-setuptools python3-wheel
VIDEO_CONVERTER_USE_SYSTEM_PACKAGES=1 PYTHON_BIN=/usr/bin/python3 ./install-web.sh
./run-web.sh
~~~

### Windows PowerShell

Install Python 3.10+ and FFmpeg/FFprobe, then:

~~~powershell
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[web]"
python run_web.py
~~~

### macOS

~~~bash
# Apple Silicon:
brew install python ffmpeg

# Intel: install Python 3.11+ from python.org and MacPorts, then:
sudo port selfupdate
sudo port install ffmpeg

git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[web]"
python run_web.py
~~~

Open http://127.0.0.1:8765. Keep the terminal open; press Ctrl+C to stop. Use python run_web.py --port 8766 for another local port.

## Docker — Web edition

Install Docker Engine and the Docker Compose plugin using the official instructions for your distribution. From the repository root:

~~~bash
mkdir -p input output logs
export VIDEO_UID="$(id -u)" VIDEO_GID="$(id -g)"
docker compose -f docker-compose.web.yml up --build -d
~~~

Open http://127.0.0.1:8765. The Docker folder picker is intentionally restricted to writable mounted output paths under /output. Add videos through the browser or place them in input/. Persistent diagnostics are written to the host logs/ directory.

Stop:

~~~bash
docker compose -f docker-compose.web.yml down
~~~

The container runs as non-root, uses a read-only root filesystem, drops Linux capabilities and publishes only on host loopback. Do not expose it to a LAN or the public Internet. Input is read-only; output and logs are host-mounted. Docker cannot open the host file manager.

## Output destination

In non-Docker local mode, the folder browser can navigate the local filesystem. The final destination must already exist and be writable by the current user. The editable path field also accepts an absolute path. The application does not elevate privileges.

In Docker mode, only explicitly mounted writable output roots are available (default /output). Mount another host directory and add its container path to VIDEO_CONVERTER_OUTPUT_ROOTS if another destination is required.

## Compression settings

Recommended defaults are MP4, H.264, Medium preset and CRF 23. These are a broad compatibility/quality/size starting point, not a guarantee for every source.

The live size estimate uses the selected files' sizes, browser-readable durations, trim ranges, codec, CRF and preset. It is intentionally shown as a range: scene complexity, source encoding, resolution, frame rate and audio can change the actual result. The estimate is not a measured sample encode or a promise. The final output size is shown after conversion.

- Lower CRF: higher visual quality and generally larger output.
- Higher CRF: smaller output and more visible quality loss.
- Slower presets: more processing time, usually better compression efficiency.
- Target-size mode: two-pass encoding aims for the requested size; exact bytes are not guaranteed.

Hover or keyboard-focus the help icon beside a setting for its explanation.

## Usage

1. Add videos using the file picker or drag-and-drop.
2. Select **Trim** beside a queued video to open the player and drag the independent start/end handles.
3. Choose an output folder and edit output filenames if required.
4. Keep the recommended settings unless you have a specific quality or size target.
5. Start conversion and monitor per-file progress.
6. Open **Logs & monitoring** to inspect or export local diagnostics.
7. Verify the resulting files before deleting originals.

## Troubleshooting

- FFmpeg not found: verify ffmpeg -version and ffprobe -version; both must be on PATH (macOS app bundles check Homebrew and MacPorts locations).
- Port 8765 busy: use python run_web.py --port 8766.
- Output folder rejected: select an existing folder writable by your user. Docker destinations must be mounted under /output.
- Browser cannot preview a trim source: preview depends on browser codec support. Try MP4/H.264 or another browser; FFmpeg may still support conversion even when browser preview does not.
- Docker Web unavailable: inspect docker compose -f docker-compose.web.yml logs -f and logs/application.log.

## Security and privacy

The local Web service binds to loopback and checks Host/Origin headers. Do not expose it through a reverse proxy or LAN without adding authentication, authorization and TLS. Source videos are processed locally. Browser uploads are staged temporarily and removed after processing. Application logs contain operational diagnostics, not media contents.
