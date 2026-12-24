# VideoConverter Roadmap — v0.4.0

Decision date: 2026-12-24
Baseline: v0.3.0 local web edition
Implementation target: Web UI + shared FFmpeg core first; desktop UI parity is a follow-up unless explicitly included after estimating its scope.

## Approved for v0.4.0

1. Output container selection: MP4, MKV, MOV, WebM, AVI. Present only codec/container combinations supported by the selected encoder and muxer. Keep the current H.264/H.265 defaults where compatible.
2. Trim before encode: start/end time controls, validation, duration preview, FFmpeg seek/trim integration. Do not re-encode outside the selected interval.
3. Processing telemetry: elapsed time, ETA (only after a stable estimate exists), current FPS/speed, output bytes, per-file and overall progress.
4. Output-size estimation: show a range with an explicit confidence/approximation label; do not imply an exact prediction. Base it on probed stream metadata and/or a bounded sample encode, then compare actual output after completion.
5. Target-size mode: user-selectable target size and a slider constrained by a conservative, resolution/duration/codec-aware feasible range. Calculate video bitrate after audio and container overhead. Use two-pass encoding where supported; clearly warn when a target is not realistically achievable or quality would be severely degraded.
6. Local diagnostics: accessible Logs & Monitoring panel, timestamped application/job events, FFmpeg stderr excerpts, encoder progress metrics, clear errors, exportable logs, bounded/rotated log storage. Keep logs local and do not expose secrets or full uploaded media.

## Packaging and deployment

- Debian package (.deb): approved. Build an amd64 package first for Ubuntu 24.04, with explicit dependencies and desktop launcher/icon; verify install, launch, upgrade/uninstall on a clean VM before publishing. Evaluate arm64 separately.
- Docker: maintain two explicit targets: headless CLI (default) and optional Web. Web must publish loopback only, use explicit read-only input and writable output mounts, non-root execution, dropped capabilities, read-only root filesystem, bounded temporary storage and configurable allowed roots. Native remains recommended for ordinary desktop users. Docker is optional.
- Windows: a GitHub Actions workflow already defines both Inno Setup installer and portable ZIP builds. These are build definitions, not proof of successful current artifacts or a verified public release. Run workflow, inspect artifacts, and test on clean Windows before marking complete.
- macOS native packages, signing/notarization and Apple Silicon/Intel verification: Coming Soon.
- Windows signed/verified public release and Docker multi-architecture publishing/security CI: Coming Soon.

## Architecture decision

Do not rewrite the application in Rust for v0.4.0. FFmpeg performs the expensive codec work, so a Rust rewrite is unlikely to materially improve encode time. It would add bindings, packaging, maintenance and cross-platform build complexity without measured evidence. Keep Python/FastAPI/PySide6 and the shared FFmpeg core. Reconsider Rust only if profiling identifies a Python-bound bottleneck or a specific native integration requirement.

## Scope boundaries

- Implement and validate the approved Web UI + shared-core capabilities first.
- Do not promise exact target output sizes; use two-pass bitrate targeting and report actual size.
- Do not claim universal codec/container compatibility; query/probe FFmpeg capabilities and validate combinations.
- Do not expose the local web service to LAN/Internet.
- No remote publishing, release tagging or destructive changes without separate authorization.
