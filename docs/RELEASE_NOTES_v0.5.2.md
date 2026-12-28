# VideoConverter v0.5.2 — synchronized native Desktop and Web release

## Release highlights

- Synchronizes application, Python package, Docker Web image, Windows installer, macOS artifacts and Debian package at version 0.5.2.
- Desktop and Web ship the same frontend and FastAPI conversion API; visual Trim selections are sent as per-file `trim_ranges` and applied by the shared FFmpeg pipeline.
- Linux package is rebuilt from the current `main` source after the cross-platform Qt WebEngine and Windows smoke-test fixes.
- Keeps the native Linux app standalone in Qt WebEngine with a loopback-only API; no external browser is launched.
- Includes visual trimming, VP8/Opus preview transcoding, H.264/H.265/VP9 options where supported, CRF/target-size modes, batch conversion and diagnostics.
- Persian README, Persian installation guide and Persian release notes are included.

## Release assets

- Ubuntu 24.04 x86_64: `video-converter_0.5.2_amd64.deb`
- Windows x64: installer `VideoConverter-Setup-0.5.2.exe` and portable ZIP
- macOS Apple Silicon: arm64 DMG and ZIP
- macOS Intel: x86_64 DMG and ZIP
- Docker Web image: `video-converter-web:0.5.2`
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
