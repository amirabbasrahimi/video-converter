# VideoConverter v0.5.2 — synchronized native Desktop and Web release

## Release highlights

- Synchronizes the application, Python package, Docker Compose deployment configuration, Windows installer, macOS artifacts and Debian package at version 0.5.2.
- Desktop and Web ship the same frontend and FastAPI conversion API; visual Trim selections are sent as per-file `trim_ranges` and applied by the shared FFmpeg pipeline.
- Linux package is rebuilt from the current `main` source after the cross-platform Qt WebEngine and Windows smoke-test fixes.
- Keeps the native Linux app standalone in Qt WebEngine with a loopback-only API; no external browser is launched.
- Includes visual trimming, VP8/Opus preview transcoding, H.264/H.265/VP9 options where supported, CRF/target-size modes, batch conversion and diagnostics.
- Persian README, Persian installation guide and Persian release notes are included.

## Release assets

- Ubuntu 24.04 x86_64: `video-converter_0.5.2_amd64.deb`
- Windows x64: installer `VideoConverter-Setup-0.5.2.exe` and portable ZIP
- macOS Apple Silicon (arm64): deferred from this release; the native CI build and smoke test passed, but the release artifact is intentionally withheld from v0.5.2 ([CI evidence](https://github.com/amirabbasrahimi/video-converter/actions/runs/52362360679)).
- macOS Intel: x86_64 DMG and ZIP
- Docker Web: `docker-compose.web.yml` is included in the source repository; CI builds and smoke-tests the image, but no Docker image is published as a separate release asset.
- `SHA256SUMS` for downloadable release artifacts

## Trim validation

The release pipeline runs a real API conversion test with a 2-second sample, applies a 0.5–1.5 second trim, and checks the resulting media duration with FFprobe. The native desktop package also runs the embedded Qt WebEngine feature-parity smoke test before publication.

## Platform notes

- The Linux DEB is built for Ubuntu 24.04 x86_64.
- FFmpeg/FFprobe are required for Windows and macOS and are installed as Linux package dependencies.
- Current Windows and macOS binaries are not code-signed; macOS builds are not notarized.

## Documentation

- [Persian README](README.fa.md)
- [Persian installation guide](docs/INSTALLATION.fa.md)
- [Persian release notes](docs/RELEASE_NOTES_v0.5.2.fa.md)
- [English installation guide](docs/INSTALLATION.md)
