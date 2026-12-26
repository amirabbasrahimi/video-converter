# VideoConverter v0.5.1 — Unified cross-platform desktop and Web release

## Highlights

- One shared frontend and conversion API across native Desktop and local Web editions.
- Visual video trimming with an embedded preview, draggable start/end controls and server-generated VP8/Opus preview media for Qt WebEngine compatibility.
- Beginner-friendly compression presets alongside advanced codec, CRF, preset and target-size controls.
- Output-folder selection, editable output names, CRF-aware size estimates, two-pass target-size encoding, batch processing, progress/ETA and diagnostics.
- Native Linux package opens a standalone Qt application window; it does not launch an external browser.
- Docker remains an optional deployment for the Web edition, with explicit input/output mounts and restricted filesystem access.
- Persian README and installation guide are included alongside the English documentation.

## Downloads

The GitHub Release workflow builds and validates:
- Ubuntu 24.04 x86_64 native .deb
- Windows x64 installer .exe
- Windows x64 portable .zip
- macOS Apple Silicon (arm64) .dmg and .zip
- macOS Intel (x86_64) .dmg and .zip
- SHA256SUMS for release assets

## Verification boundaries

- Linux source suite, lint, embedded Qt WebEngine smoke test and packaged Debian smoke test were run locally.
- Docker image rebuild is subject to registry/network availability; do not treat the previously running 0.5.0 container as proof of the 0.5.1 image.
- Windows and macOS binaries are built on native GitHub Actions runners. They require successful release workflow completion; real-device visual testing remains outstanding.
- macOS builds are not signed or notarized. Windows builds are not code-signed.

## Installation

See [English installation guide](docs/INSTALLATION.md) and [Persian installation guide](docs/INSTALLATION.fa.md).
