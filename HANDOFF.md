# VideoConverter — Handoff

Date: 2026-12-24

## Current state
Version 0.2 is implemented in:
 /home/amirabbas/Documents/Projects/VideoConverter

Public GitHub repository:
https://github.com/amirabbasrahimi/video-converter

Branch: main
Latest code commit: 6a5f558

## Version 0.2 features
- PySide6 desktop UI replacing Tkinter.
- Visible Start compression button; disabled until the queue has files and an output path.
- Native OS file and folder dialogs, drag-and-drop and Add folder (non-recursive).
- Editable output filename per queue row; blank falls back to source_compressed.mp4.
- H.264 / H.265 with codec-specific recommended CRF; encoding speed presets.
- Batch queue, per-file and overall progress, cancellation, failure statuses.
- Shared FFmpeg core and headless CLI.
- Docker image for headless conversion; runs as non-root by default.
- Linux install-desktop.sh creates a venv and .desktop launcher in the applications menu.
- Windows x64 PyInstaller folder package, portable ZIP and Inno Setup installer workflow.
- macOS explicitly marked Coming soon; native packaging, signing and testing are not complete.

## Run locally (Linux)
Requirements: Python 3.10+, FFmpeg/FFprobe, python3-venv.
~~~bash
sudo apt install ffmpeg python3-venv
./install-desktop.sh
~~~
Then launch VideoConverter from the desktop application menu, or:
~~~bash
.venv/bin/python -m videoconverter
~~~

## Docker / CLI
~~~bash
docker build -t video-converter:0.2.0 .
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/input:/input:ro" -v "$PWD/output:/output" video-converter:0.2.0 --input /input/video.mkv --output-dir /output
~~~

## Tests and verification
- Core unit tests: 8 passed locally.
- Local compileall: passed.
- Local real FFmpeg CLI integration: MKV converted to a custom-named MP4; FFprobe confirmed H.264/AAC streams.
- Local Docker build: passed.
- Local Docker smoke conversion: passed; output file written to host-mounted directory and FFprobe confirmed H.264 160x120.
- GitHub CI run 51647109924: passed (Ruff, unit tests including offscreen Qt GUI smoke, compileall and Docker build).
- GitHub CI run 51647070298: passed for the preceding commit.
- Windows packaging run 51645995960: succeeded; Windows lint/tests, PyInstaller standalone folder, Inno Setup installer and artifact upload all passed. This run used an earlier v0.2 code commit before the final metadata read-only and reserved filename hardening.
- Windows packaging run 51647341276: latest-code build dispatched and pending at last handoff update.
- PySide6 could not be installed directly on the development host because its configured proxy cannot reach the Python package index. GUI tests were therefore executed on GitHub Actions with Qt runtime libraries and offscreen platform.
- Linux desktop installation script has not been run locally for the same PySide6 package-index restriction.

## Distribution / legal boundary
Windows workflow uploads reviewable GitHub Actions artifacts. It does not automatically publish a public GitHub Release. Before public binary redistribution, verify exact FFmpeg build configuration/source obligations and Qt/PySide6 LGPL notices; see docs/THIRD_PARTY_NOTICES.md. No Windows code-signing certificate is configured, so SmartScreen may show an unknown-publisher warning.

## Next steps
1. Confirm the latest Windows workflow run and download both installer and portable ZIP artifacts.
2. Install and launch the Linux desktop build locally once PySide6 can be installed; inspect native file dialog sidebar and overall visual polish.
3. Test the Windows installer and portable package on a clean Windows machine.
4. Perform visual quality/size/time comparisons on representative real footage.
5. Plan macOS packaging, signing/notarization and Apple Silicon/Intel testing.
