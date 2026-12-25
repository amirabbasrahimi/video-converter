# VideoConverter 0.4.0

Stable cross-platform release of the local Web interface.

## Highlights

- Visual per-video trim editor with a real video player, seeking, dual draggable in/out handles, selected duration and playback clamping.
- Full local output-folder browsing in native mode, subject to the current user's filesystem permissions. Docker remains restricted to explicitly mounted writable output roots.
- CRF-aware output-size estimate range that updates with selected files, trim ranges, codec, quality and encoding preset. Estimates are heuristic, not a guaranteed size.
- Recommended defaults: MP4, H.264, Medium preset and CRF 23.
- Contextual hover/focus help for each compression setting.
- Expanded browser/API/FFmpeg/FFprobe diagnostics with persistent logs and export.
- Windows x64 installer and portable ZIP.
- Ubuntu 24.04 .deb package with APT-managed Python and FFmpeg dependencies.
- macOS DMG and ZIP for Apple Silicon and Intel.
- SHA256 checksums for all published artifacts.

## Downloads

See the GitHub Release assets for:

- video-converter_0.4.0_all.deb
- VideoConverter-Setup-0.4.0.exe
- VideoConverter-Portable-Windows-x64.zip
- VideoConverter-macOS-arm64.dmg and .zip
- VideoConverter-macOS-x86_64.dmg and .zip
- SHA256SUMS

## Platform requirements and limitations

- Ubuntu package: Ubuntu 24.04; APT installs FFmpeg and Python Web dependencies.
- Windows: x64; FFmpeg and FFprobe must be installed separately and available on PATH.
- macOS: separate Intel and Apple Silicon app bundles; FFmpeg and FFprobe are installed separately using Homebrew.
- Windows packages are currently unsigned. macOS packages are unsigned and not notarized; Gatekeeper may require Finder Control-click → Open.
- Browser trim preview depends on the browser's codec support. MP4/H.264 and MKV/H.264 were verified in Chromium.
- The output-size estimate is a broad CRF-aware heuristic. Actual output depends on source content and encoder behavior.
- Docker output browsing is restricted to writable mounted paths under /output; native mode can browse all local paths that the current user can access and write.

## Security

The Web service binds to loopback only and applies Host/Origin checks. Do not expose it to a LAN or public network without a separate security design. Uploaded source files are staged locally and removed after processing.

## Third-party components

FFmpeg is not bundled in Windows or macOS packages. The Ubuntu package uses the distribution FFmpeg dependency. See docs/THIRD_PARTY_NOTICES.md for dependency licensing notes.
