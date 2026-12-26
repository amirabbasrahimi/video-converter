# VideoConverter v0.5.0 — Unified desktop and Web interface

## Highlights

- Desktop and Web now use the same HTML/CSS/JavaScript frontend and FastAPI conversion service.
- Linux, Windows installer, Windows portable and macOS builds open a standalone application window with an embedded Qt WebEngine view; no external browser is launched.
- Desktop now includes the Web edition's visual trim editor, all supported output containers and codecs, CRF and two-pass target-size modes, size estimates, progress/ETA, directory browser and diagnostics.
- The desktop app starts the API on a random loopback-only port and shuts it down with the application window.
- The Web edition remains available as a browser-based local service and Docker deployment. Docker continues to restrict filesystem access to explicit mounts.

## Compatibility

- Linux package: Ubuntu 24.04 x86_64 DEB.
- Windows: x64 installer and portable ZIP.
- macOS: Apple Silicon and Intel app bundles; macOS 14 Sonoma or newer.
- FFmpeg and FFprobe are required. Linux installs FFmpeg through APT; Windows and macOS require the tools to be installed separately and available on PATH.

## Architecture

The desktop shell embeds Qt WebEngine and hosts the same FastAPI app on a dynamically assigned `127.0.0.1` port. It does not open a system browser or bind to a LAN interface. The Web and Docker editions continue to use their separate Web launchers.

## Verification

Release acceptance requires the full unit/integration suite, embedded WebEngine feature-parity smoke test, real FFmpeg conversion, PyInstaller bundle smoke test, DEB install/upgrade test and successful GitHub Actions builds for Windows, Linux and both macOS architectures. This file is not evidence that those gates have passed; see the session handoff and release workflow results.
