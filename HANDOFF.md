# VideoConverter — Handoff

Date: 2026-12-24

## Current state
Version 0.2 is under development in:
 /home/amirabbas/Documents/Projects/VideoConverter

Public GitHub repository:
https://github.com/amirabbasrahimi/video-converter

Base branch: main. The original v0.1 Tkinter application is being replaced by a PySide6 desktop application.

## Version 0.2 scope
- PySide6 desktop UI, replacing Tkinter.
- Visible Start compression button, drag-and-drop queue and native file/folder dialogs.
- Add folder support (non-recursive scan).
- Editable output filename per queue row; blank name falls back to source_compressed.mp4.
- H.264 / H.265 settings, progress, cancellation and collision-safe outputs.
- Shared FFmpeg core and headless CLI.
- Docker image for headless conversion.
- Linux desktop launcher installer.
- Windows x64 installer and portable ZIP build workflow.
- macOS explicitly marked Coming soon pending native packaging, signing and testing.

## Development commands
~~~bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[gui,build]"
python -m videoconverter
python -m unittest discover -s tests -v
ruff check .
~~~

## Docker
~~~bash
docker build -t video-converter:0.2.0 .
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/input:/input:ro" -v "$PWD/output:/output" video-converter:0.2.0 --input /input/video.mkv --output-dir /output
~~~

## Linux desktop install
Requirements: Python 3.10+, python3-venv, FFmpeg/FFprobe.
~~~bash
sudo apt install ffmpeg python3-venv
./install-desktop.sh
~~~

## Packaging
- Windows workflow: .github/workflows/windows-release.yml; manual dispatch builds installer and portable ZIP as reviewable GitHub Actions artifacts.
- Linux desktop menu integration: install-desktop.sh.
- macOS: Coming soon. No macOS binary is currently produced.
- See docs/THIRD_PARTY_NOTICES.md: packaged Qt and FFmpeg binaries require license/provenance review before public redistribution.

## Known validation limits
The development host cannot reach the Python package index through its configured proxy, so PySide6 cannot currently be installed locally. Source compilation and core/CLI integration tests can run locally; GUI import/smoke tests and Windows packaging are delegated to GitHub Actions. Do not claim a locally rendered PySide6 GUI or Windows installer until those workflows succeed.

## Previous version
The v0.1 implementation remains in Git history. Its prior handoff is superseded by this document.
See docs/DEVELOPMENT_LOG.md for session-by-session evidence.
