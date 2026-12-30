# Technology Decision Record — VideoConverter

- Status: Accepted for the current architecture; framework migration remains deferred pending a measured proof of concept.
- Date: 2026-12-30
- Scope: Web, Linux, Windows and macOS editions; shared UI and media-processing behavior.
- Baseline release: v0.5.2

## Context

VideoConverter currently uses a shared TypeScript/JavaScript frontend, a Python application/API layer (FastAPI), a PySide6/Qt WebEngine desktop shell, and FFmpeg/FFprobe as external media tools. The desktop and Web editions share the frontend and media command/probe logic. Desktop and Web have separate process-lifecycle adapters (Qt worker and asyncio subprocess respectively).

The desired outcomes are lower download/install footprint, lower idle memory and startup cost, predictable media processing, long-term maintainability, and feature parity across supported platforms. These are separate concerns and must be measured independently.

## Evidence from the v0.5.2 Linux amd64 package

Measured from `dist/video-converter_0.5.2_amd64.deb` on the development workstation:

- DEB archive size: 147,948,946 bytes (about 141 MiB / 148 MB decimal).
- Debian `Installed-Size`: 433,092 KiB (about 423 MiB).
- Largest bundled file: `libQt6WebEngineCore.so.6`, 204,730,336 bytes.
- ICU shared data: `libicudata.so.73`, 32,035,480 bytes; `icudtl.dat`, 10,467,680 bytes.
- Qt WebEngine DevTools resources: 11,698,477 bytes.
- Main application executable: 5,687,360 bytes.
- Python shared runtime: 5,837,024 bytes.
- FFmpeg/FFprobe are declared system dependencies and are not the dominant bundled payload.

The package's `_internal` directory is approximately 417 MiB after extraction. The dominant footprint is the embedded Qt WebEngine runtime, not Python application code or the FFmpeg command wrapper.

Runtime/build environment observed: Python 3.11.9, PySide6/Qt 6.12.1, Qt WebEngine Python binding present, FFmpeg 6.1.1, Node 24.22.3. Rust/Cargo are not installed. No toolchain was installed as part of this audit.

## Decision

1. Keep FFmpeg/FFprobe as the media-processing engine. Do not rewrite codecs, demuxers, encoders or filters in Rust/C++.
2. Keep the existing Python application layer and shared frontend for the v0.5.x maintenance line. Python currently orchestrates native FFmpeg subprocesses; a language rewrite is not evidence of faster encoding.
3. Do not introduce a C++ media engine now. C++ is appropriate only if a concrete requirement needs direct libav* API integration, a native Qt/QML UI, or a specialized native/GPU module that cannot be met cleanly through FFmpeg CLI and existing interfaces.
4. Do not adopt a mixed Rust+C++ core by default. It would increase build, ABI, debugging, packaging and cross-platform maintenance costs without a demonstrated bottleneck.
5. Keep Qt WebEngine as the stable desktop shell until a Tauri proof of concept demonstrates better total user outcomes. Qt WebEngine is currently the main package-size target, so Tauri merits a focused evaluation, not an immediate migration.
6. Evaluate Tauri 2 as a thin desktop shell reusing the existing frontend and a stable backend contract. Its use of system WebViews can reduce bundled browser payload, but platform-specific WebView versions and Linux WebKitGTK dependencies must be treated as compatibility and packaging risks.
7. Consider Rust/Axum or a Rust core only after profiling identifies material CPU, memory, I/O, scheduling or startup cost in the Python layer. If justified, migrate one bounded service behind a versioned JSON/IPC contract and retain the Python implementation as a parity oracle during transition.

## Technology roles

| Concern | Current decision | Revisit condition |
|---|---|---|
| Frontend | TypeScript/JavaScript shared UI | Keep unless product UI needs change |
| Web API | Python/FastAPI | Profile shows API/runtime bottleneck or deployment need |
| Desktop shell | PySide6 + Qt WebEngine | Tauri PoC proves smaller package and parity |
| Media engine | FFmpeg/FFprobe | Do not replace; extend via supported interfaces |
| Native extensions | None required now | Direct libav, GPU, or OS integration need |
| Systems language | No Rust core yet | Benchmark proves orchestration/resource bottleneck |
| C++ | No custom C++ engine yet | Native Qt/QML or specialized native module is justified |

## Consequences and risks

- This avoids a high-risk rewrite and preserves the v0.5.2 behavior baseline.
- The current Qt WebEngine package footprint remains large until a validated shell alternative or packaging change is delivered.
- Tauri does not bundle one identical browser engine across platforms: WebView2 is used on Windows, WKWebView on macOS, and WebKitGTK on Linux. Browser/runtime differences must be included in parity tests.
- Qt 6.12 is an LTS release with a five-year maintenance period under Qt's LTS model; access to extended LTS patch releases is subject to Qt's commercial terms. Starting with Qt 6.12, Qt WebEngine is released separately and follows its own update cadence. Pin and verify compatible Qt and WebEngine versions and keep Chromium security updates on the release checklist.
- PySide/Qt and FFmpeg redistribution licenses/build configurations must continue to be reviewed for each release. Keep notices, source/relink obligations where applicable, and an SBOM.

## Required validation before changing the desktop shell

A Tauri prototype must be isolated from the production branch and must:

- Reuse the same frontend assets and documented API contract.
- Implement file selection, preview, trim, CRF/size estimate, conversion, progress, cancellation, logs, output path selection and local-only security boundaries.
- Build Linux amd64 first; then Windows x64 and macOS Intel/ARM64 in CI before any migration decision.
- Measure compressed download size, installed footprint, cold/warm startup, idle and conversion peak RSS, CPU use, preview stability and full regression results on the same host/media corpus.
- Verify Linux WebKitGTK dependencies and Windows WebView2 provisioning; verify macOS WKWebView behavior.
- Meet 100% functional parity for all release-critical features, with no regression in trim accuracy, output quality or job cancellation.
- Include license/SBOM review and update strategy for system WebView dependencies.

A Tauri migration is approved only if the measured reduction in package size/startup/resource use is material and the maintenance burden does not increase unacceptably. Otherwise retain Qt and optimize the existing bundle.

## Required validation before Rust/C++ migration

- Profile Python/API/worker overhead separately from FFmpeg encode/decode time.
- Measure process launch/probe overhead, queue scheduling, file I/O, memory copies, idle memory, and peak RSS.
- Require reproducible benchmark improvement in the targeted metric and unchanged output semantics.
- Use stable process/JSON or C ABI boundaries; do not expose unstable C++ ABI across Rust boundaries.
- Preserve the current Python implementation until parity and rollback criteria pass.

## References

- Tauri WebView versions: https://v2.tauri.app/reference/webview-versions/
- Tauri process model: https://v2.tauri.app/concept/process-model/
- Qt release/LTS policy: https://doc.qt.io/qt-6/qt-releases.html
- Qt 6.12 LTS announcement: https://www.qt.io/blog/qt-6.12-released
- Qt WebEngine separate release cadence: https://www.qt.io/blog/new-release-cadence-for-qt-webengine-and-qt-pdf
- FFmpeg libraries and framework: https://ffmpeg.org/about.html
