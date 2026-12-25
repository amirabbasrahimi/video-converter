# VideoConverter Roadmap — v0.4.0

Decision date: 2026-12-25
Release target: Stable v0.4.0
Canonical interface: Local Web UI shared by Ubuntu/Linux, Windows and macOS. Docker is optional.

## Release scope

1. **Visual trim — implemented and browser-tested.** Each queued video has its own player-based trim editor, seek controls, independent draggable in/out handles, selected duration and playback clamping. The per-file range reaches the API and FFmpeg for quality and two-pass target-size conversion.
2. **Output destination — implemented.** Non-Docker local mode can browse the filesystem and select any existing directory writable by the current user. The editable absolute-path field is supported. Docker mode remains intentionally restricted to explicit writable mounts, by default /output.
3. **Compression defaults and UX — implemented.** MP4, H.264, Medium and CRF 23 are the recommended defaults. Contextual help is available on hover and keyboard focus for format, codec, preset, output mode, target size and CRF.
4. **Size estimate — implemented as a heuristic range.** The estimate responds to source file size, browser-readable duration, trim range, codec, CRF and preset. It is not a sample encode and cannot promise a final size; scene complexity, source encoding, resolution, frame rate and audio remain material.
5. **Target size — implemented with limits.** Two-pass encoding targets an approximate file size and reports actual output/deviation. Exact bytes are not guaranteed; extremely small targets may be infeasible.
6. **Diagnostics — implemented.** Browser errors/rejected promises, API/HTTP errors, job lifecycle, FFprobe stderr and FFmpeg errors are persisted and exportable. Docker logs are host-mounted.
7. **Cross-platform distribution — release pipeline prepared.** Ubuntu 24.04 .deb, Windows x64 installer/portable ZIP, macOS Apple Silicon and Intel DMG/ZIP, plus SHA256SUMS. The same Web UI is packaged for each platform. FFmpeg is an OS-managed prerequisite: APT on Ubuntu, separately installed on Windows, Homebrew on macOS. macOS artifacts are currently unsigned/not notarized.

## Package architecture

- Debian package installs the Python Web app and system dependencies; it does not bundle Qt or FFmpeg.
- Windows and macOS bundles package the Web launcher and Python runtime using PyInstaller; FFmpeg/FFprobe are installed separately.
- The optional PySide6 native GUI remains available from source, but is not the canonical feature-complete downloadable interface.
- Docker Web remains a separate deployment target with read-only input, writable output/log mounts, non-root execution and loopback-only publishing.

## Verification status

### Local checks completed

- Core unit tests: 13/13 passed, including CRF/preset estimate monotonicity and trim scaling.
- Python compileall, Node syntax check, shell syntax and Compose configuration passed.
- Debian package built as Architecture: all; package metadata and extracted import/static assets inspected. No PySide6 or FFmpeg binary is bundled.
- Native local Web server returned healthy status and successfully converted a trimmed video to a writable destination under /tmp, outside the project directory.
- Docker Web container restarted healthy with the updated UI.
- Browser E2E passed: dynamic estimate changes with CRF and preset, tooltip content appears on hover, output folder browser navigates to a mounted subfolder, visual trim handles move by mouse, and FFmpeg output duration matches the selected range.

### Pending CI/release checks

- Full FastAPI TestClient suite and Ruff must pass on GitHub Actions. Local installation of httpx/Ruff was blocked by the machine's network proxy; do not mark those local checks as passed.
- Windows installer/portable build and packaged-launcher smoke test.
- macOS arm64 and x86_64 app bundle builds and smoke tests.
- Ubuntu .deb installation test on a clean runner.
- Docker CI conversion smoke test.
- GitHub Release publication only after all required jobs pass.

## Known limitations

- Browser preview depends on native browser codec support. MP4/H.264 and MKV/H.264 were verified in Chromium. FFmpeg may support a source that the browser cannot preview.
- Output-size estimate is a broad heuristic, not a sample transcode or reliable byte prediction.
- Windows and macOS require a separate FFmpeg/FFprobe installation. macOS app bundles are unsigned and not notarized until signing credentials and notarization are configured.
- The native PySide6 GUI is not feature-equivalent to the canonical Web interface and is not included in the platform release packages.
- Docker folder browsing is restricted to mounted writable locations by design.

## Release gate

Push the reviewed changes to a branch, open a pull request, and wait for CI. After all Windows, Linux, macOS and Docker release jobs pass, merge to main, create tag v0.4.0, and let the release workflow publish the installers and checksums. Do not publish a partial set of platform assets.
